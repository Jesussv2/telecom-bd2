"""Regresiones de los bypass, persistencia y actualización compatible de claves."""
import hashlib
import json
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from app.passwords import CURRENT, CURRENT_JSON, LEGACY, LEGACY_JSON, digest
from web_api.identity import DDL, IdentityError, Store
from tests_web.test_identity import USERS


class AccessSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'cuentas.db'
        self.store = Store(test_path=self.path)
        self.store.seed(USERS)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def status(self, name='inexistente', password='Incorrecta de prueba!', host='127.0.0.1'):
        try:
            self.store.login(name, password, host)
            return 200
        except IdentityError as exc:
            return exc.status

    def legacy(self):
        with self.store.db(True) as run:
            salt = 'ab' * 16
            run('UPDATE auth_users SET salt=:salt,password_hash=:hash,password_params=:params WHERE username=:name',
                salt=salt, hash=digest(USERS['ana.prueba']['password'], salt, LEGACY),
                params=LEGACY_JSON, name='ana.prueba')

    def events(self, action):
        with self.store.db() as run:
            return self.store.rows(run('SELECT actor,target FROM auth_events WHERE action=:action', action=action))

    def test_valid_account_cannot_reset_another_accounts_failures(self):
        for i in range(10):
            self.assertEqual(self.status('inexistente'), 401)
            token, _ = self.store.login('lector.prueba', USERS['lector.prueba']['password'], '127.0.0.1')
            self.store.logout(token, 'lector.prueba')
        self.assertEqual(self.status(), 429)
        self.assertEqual(self.status(), 429)
        self.assertEqual(len(self.events('ACCESO_FALLIDO')), 10)
        self.assertEqual(len(self.events('ACCESO_BLOQUEADO')), 1)

    def test_local_users_are_independent_and_rotating_origin_does_not_bypass(self):
        for i in range(10):
            self.assertEqual(self.status('ANA.PRUEBA', host='192.0.2.' + str(i + 1)), 401)
        self.assertEqual(self.status('ana.prueba', USERS['ana.prueba']['password'], '127.0.0.1'), 429)
        self.assertEqual(self.status('lector.prueba', USERS['lector.prueba']['password']), 200)
        self.assertEqual(self.status('otra.cuenta'), 401)

    def test_failures_events_and_window_survive_restart_without_secret_data(self):
        with patch('web_api.identity.time.time', return_value=100000):
            for i in range(10):
                self.assertEqual(self.status(), 401)
            self.store.close()
            self.store = Store(test_path=self.path)
            self.assertEqual(self.status(), 429)
        with patch('web_api.identity.time.time', return_value=100061):
            self.assertEqual(self.status(), 401)
        events = self.events('ACCESO_FALLIDO') + self.events('ACCESO_BLOQUEADO')
        for event in events:
            self.assertEqual(event['actor'], 'anonimo')
            self.assertNotIn('Incorrecta de prueba!', event['target'])
            target = json.loads(event['target'])
            self.assertEqual(set(target), {'usuario_intentado', 'origen_sha256', 'motivo'})
            self.assertEqual(target['origen_sha256'], hashlib.sha256(b'127.0.0.1').hexdigest())

    def test_concurrent_reservations_from_distinct_stores_enforce_quota(self):
        second = Store(test_path=self.path)
        stores = [self.store, second]
        try:
            def attempt(i):
                try:
                    stores[i % 2].login('inexistente', 'Incorrecta concurrente!', '::1')
                except IdentityError as exc:
                    return exc.status
            with ThreadPoolExecutor(4) as pool:
                statuses = list(pool.map(attempt, range(14)))
            self.assertEqual(statuses.count(401), 10)
            self.assertEqual(statuses.count(429), 4)
        finally:
            second.close()

    def test_late_success_does_not_decrement_new_window(self):
        with patch('web_api.identity.time.time', return_value=100000):
            old = self.store.reserve_attempt('ana.prueba', '127.0.0.1')
        with patch('web_api.identity.time.time', return_value=100061):
            current = self.store.reserve_attempt('ana.prueba', '127.0.0.1')
            with self.store.db(True) as run:
                self.store.release_attempt(run, old)
                for key, _ in current:
                    self.assertEqual(run('SELECT attempts FROM auth_attempts WHERE host_hash=:key', key=key).fetchone()[0], 1)

    def test_remote_origin_limit_covers_rotating_accounts(self):
        with patch('web_api.identity.verify', return_value=False):
            for i in range(100):
                self.assertEqual(self.status('falsa.' + str(i), host='192.0.2.10'), 401)
            self.assertEqual(self.status('cuenta.distinta', host='192.0.2.10'), 429)
            self.assertEqual(self.status('cuenta.distinta', host='192.0.2.11'), 401)

    def test_loopback_origin_limit_covers_rotating_accounts(self):
        with patch('web_api.identity.verify', return_value=False):
            for i in range(200):
                self.assertEqual(self.status('local.' + str(i), host='127.0.0.1'), 401)
            self.assertEqual(self.status('local.extra', host='127.0.0.1'), 429)
            self.assertEqual(self.status('local.extra', host='::1'), 401)

    def test_disabled_during_verification_cannot_receive_session(self):
        entered = threading.Event()
        release = threading.Event()
        from web_api.identity import verify as original
        def held(*args, **kwargs):
            valid = original(*args, **kwargs)
            entered.set()
            release.wait(5)
            return valid
        with patch('web_api.identity.verify', side_effect=held), ThreadPoolExecutor(1) as pool:
            task = pool.submit(self.status, 'lector.prueba', USERS['lector.prueba']['password'])
            self.assertTrue(entered.wait(5))
            self.store.update_user('lector.prueba', 'Lector Prueba', 'reader', False, False, 'ana.prueba')
            release.set()
            self.assertEqual(task.result(10), 401)
        with self.store.db() as run:
            self.assertEqual(run('SELECT COUNT(*) FROM auth_sessions').fetchone()[0], 0)

    def test_old_hash_upgrades_after_success_preserving_sessions_and_flags(self):
        token, _ = self.store.login('ana.prueba', USERS['ana.prueba']['password'], '127.0.0.1')
        self.legacy()
        self.assertEqual(self.status('ana.prueba'), 401)
        with self.store.db() as run:
            self.assertEqual(run('SELECT password_params FROM auth_users WHERE username=:name', name='ana.prueba').fetchone()[0], LEGACY_JSON)
        new_token, user = self.store.login('ana.prueba', USERS['ana.prueba']['password'], '127.0.0.1')
        self.assertTrue(user['admin'])
        self.assertFalse(user['must_change'])
        self.assertEqual(self.store.session(token)['username'], 'ana.prueba')
        with self.store.db() as run:
            row = self.store.rows(run('SELECT * FROM auth_users WHERE username=:name', name='ana.prueba'))[0]
        self.assertEqual(json.loads(row['password_params']), CURRENT)
        self.assertEqual(row['password_algorithm'], 'scrypt')
        self.assertEqual(row['password_hash'], digest(USERS['ana.prueba']['password'], row['salt']))
        self.assertEqual(len(self.events('ACTUALIZAR_HASH')), 1)
        self.store.close()
        self.store = Store(test_path=self.path)
        self.assertEqual(self.store.session(new_token)['username'], 'ana.prueba')

    def test_concurrent_legacy_logins_both_succeed_and_upgrade_once(self):
        self.legacy()
        second = Store(test_path=self.path)
        barrier = threading.Barrier(2)
        from web_api.identity import verify as original
        calls = threading.local()
        def synchronized(*args, **kwargs):
            result = original(*args, **kwargs)
            if not getattr(calls, 'seen', False):
                calls.seen = True
                barrier.wait(5)
            return result
        try:
            with patch('web_api.identity.verify', side_effect=synchronized), ThreadPoolExecutor(2) as pool:
                futures = [pool.submit(s.login, 'ana.prueba', USERS['ana.prueba']['password'], '::1') for s in (self.store, second)]
                for future in futures:
                    self.assertEqual(future.result(15)[1]['username'], 'ana.prueba')
            self.assertEqual(len(self.events('ACTUALIZAR_HASH')), 1)
        finally:
            second.close()

    def test_untrusted_profile_is_bounded_and_fails_closed(self):
        with self.store.db(True) as run:
            run('UPDATE auth_users SET password_params=:params WHERE username=:name',
                params='{"n":1099511627776,"r":8,"p":1,"dklen":64}', name='ana.prueba')
        self.assertEqual(self.status('ana.prueba', USERS['ana.prueba']['password']), 401)
        self.assertEqual(len(self.events('ACTUALIZAR_HASH')), 0)

    def test_old_sqlite_schema_gets_legacy_metadata_without_changing_hash(self):
        self.store.close()
        old_path = Path(self.temp.name) / 'antigua.db'
        with sqlite3.connect(old_path) as conn:
            sql = DDL[1]
            start = sql.index(', password_algorithm')
            end = sql.index(', created NUMBER')
            conn.execute(sql[:start] + sql[end:])
            salt = 'ac' * 16
            old_hash = digest(USERS['ana.prueba']['password'], salt, LEGACY)
            conn.execute('INSERT INTO auth_users VALUES (?,?,?,?,?,?,?,?,?)',
                         ('ana.prueba','Ana Prueba','operator',1,1,1,salt,old_hash,1))
        conn.close()
        self.store = Store(test_path=old_path)
        with self.store.db() as run:
            row = self.store.rows(run('SELECT * FROM auth_users'))[0]
        self.assertEqual(row['password_hash'], old_hash)
        self.assertEqual(row['password_params'], LEGACY_JSON)
        self.assertTrue(self.store.login('ana.prueba', USERS['ana.prueba']['password'], '::1')[1]['must_change'])

    def test_legacy_password_change_revokes_sessions_and_uses_new_profile(self):
        self.legacy()
        self.store.password('ana.prueba', 'Nueva clave elegida personalmente!', 'ana.prueba', USERS['ana.prueba']['password'])
        with self.store.db() as run:
            self.assertEqual(run('SELECT password_params FROM auth_users WHERE username=:name', name='ana.prueba').fetchone()[0], CURRENT_JSON)
        self.assertEqual(self.status('ana.prueba', USERS['ana.prueba']['password']), 401)
        self.assertEqual(self.status('ana.prueba', 'Nueva clave elegida personalmente!'), 200)

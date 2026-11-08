import os
import unittest
from unittest.mock import patch
from app.desktop_environment import profile_environment,configure_profile,make_service


class DesktopEnvironmentTests(unittest.TestCase):
    def profile(self):
        tag='abcdef012345';prefix='BD2_D_'+tag.upper()
        return {'tag':tag,'schema':prefix+'_B','mongo_db':'telecom_desktop_'+tag,'oracle_dsn':'127.0.0.1:1521/FREEPDB1',
                'operator':{'oracle_user':prefix+'_O','oracle_password':'fake','mongo_user':'desktop_operator','mongo_password':'fake'},
                'reader':{'oracle_user':prefix+'_R','oracle_password':'fake','mongo_user':'desktop_reader','mongo_password':'fake'}}

    def test_both_roles_point_to_the_same_private_copy(self):
        config=self.profile();operator=profile_environment(config);reader=profile_environment(config,True)
        self.assertEqual(operator['MONGO_DB'],reader['MONGO_DB'])
        self.assertEqual(operator['TELECOM_ORACLE_SCHEMA'],reader['TELECOM_ORACLE_SCHEMA'])
        self.assertNotEqual(operator['ORACLE_USER'],reader['ORACLE_USER'])
        self.assertEqual(reader['TELECOM_READONLY'],'1')

    def test_source_targets_and_source_credentials_are_rejected(self):
        for key,value in [('schema','TELECOM_OWNER'),('mongo_db','telecom_operaciones')]:
            config=self.profile();config[key]=value
            with self.assertRaises(PermissionError):profile_environment(config)
        config=self.profile();config['operator']['oracle_user']='TELECOM_APP'
        with self.assertRaises(PermissionError):profile_environment(config)

    def test_direct_desktop_start_has_no_source_fallback(self):
        with patch.dict(os.environ,{'TELECOM_DESKTOP_PROFILE':''}):
            with self.assertRaises(PermissionError):configure_profile()
        with patch.dict(os.environ,{'TELECOM_DESKTOP_COMPARISON':''}),patch('app.service.Service') as service:
            with self.assertRaises(PermissionError):make_service()
            service.assert_not_called()

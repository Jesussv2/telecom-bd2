import unittest
from decimal import Decimal
from bson import BSON
from bson.decimal128 import Decimal128
from app.service import Service
from app.numbers import bson_decimal,exact_total
from web_api.changes import version
from web_api.server import safe


class ExactNumberTests(unittest.TestCase):
    def test_mongo_search_only_binds_representable_integers(self):
        service = object.__new__(Service)
        for digits, expected in [('00001', 1), (str(2**63-1), 2**63-1),
                                 (str(2**63), None), ('89000000000000000001', None)]:
            with self.subTest(query=digits):
                query = service._query('consumos_servicio', digits)
                BSON.encode(query)
                matches = query['$or']
                self.assertIn({'origen': {'$regex': digits, '$options': 'i'}}, matches)
                values = [term['id_linea'] for term in matches if 'id_linea' in term]
                self.assertEqual(values, [] if expected is None else [expected])

    def test_bson_decimal_version_distinguishes_type_and_encoding(self):
        values=[Decimal128('1.00'),Decimal128('1.0'),'1.00',1.0,Decimal('1.00')]
        self.assertEqual(len({version({'x':value}) for value in values}),len(values))
        self.assertEqual(version({'x':Decimal128('NaN')}),version({'x':Decimal128('NaN')}))
        self.assertEqual(safe({'x':Decimal128('1E+6144')})['x'],'1.000000000000000000000000000000000E+6144')
        self.assertEqual(safe({'x':float('nan')})['x'],'NaN')
        self.assertEqual(safe({'x':float('inf')})['x'],'Infinity')

    def test_total_keeps_more_than_default_decimal_context(self):
        result=exact_total([Decimal128('1234567890123456789012345678901.124'),Decimal128('0.0001')])
        self.assertEqual(str(result),'1234567890123456789012345678901.1241')

    def test_rejects_inexact_and_nonfinite_input(self):
        for value in ['0.12345678901234567890123456789012345','1E-6177','1E+6145','NaN','Infinity']:
            with self.subTest(value=value),self.assertRaises((ValueError,ArithmeticError)):
                bson_decimal(value)

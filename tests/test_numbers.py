import unittest
from decimal import Decimal
from bson.decimal128 import Decimal128
from app.numbers import bson_decimal,exact_total
from web_api.changes import version
from web_api.server import safe


class ExactNumberTests(unittest.TestCase):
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

import unittest
from web_api.validation import normalize_phone,normalize_email,validate_form,FormValidationError
from app.metadata import fields
from scripts.modelo_telecom import fixture

class FormatTests(unittest.TestCase):
    def client(self):
        rows,_=fixture(); return dict(zip(fields('CLIENTE'),rows['CLIENTE'][0]))
    def test_phone_canonicalization_and_rejection(self):
        for value in ['970000001','+51 970 000 001','0051 (970) 000-001','51970000001']:
            self.assertEqual(normalize_phone(value),'970000001')
            self.assertEqual(normalize_phone(value,True),'+51970000001')
        for value in ['97000000','870000001','+52 970000001','9abcdefgh','970000001 ext.2','٩٧٠٠٠٠٠٠١']:
            with self.subTest(value=value),self.assertRaises(ValueError): normalize_phone(value)
    def test_documents_preserve_zeroes_and_require_exact_length(self):
        for kind,value in [('DNI','00123456'),('CE','001234567'),('RUC','20990000006')]:
            values=dict(self.client(),tipo_documento=kind,numero_documento=value)
            self.assertEqual(validate_form('CLIENTE',values)['numero_documento'],value)
            with self.assertRaises(FormValidationError) as error: validate_form('CLIENTE',dict(values,numero_documento=value+'0'))
            self.assertIn('numero_documento',error.exception.errors)
    def test_email_and_optional_contacts(self):
        self.assertEqual(normalize_email('Ana+ventas@EMPRESA.PE'),'Ana+ventas@empresa.pe')
        for value in ['ana','ana@@empresa.pe','a..b@empresa.pe','ana@-empresa.pe','ana@empresa',' ana@empresa.pe','ana@empresa..pe']:
            with self.subTest(value=value),self.assertRaises(ValueError): normalize_email(value)
        values=validate_form('CLIENTE',dict(self.client(),correo='',telefono_contacto=''))
        self.assertEqual(values['correo'],'')
        self.assertEqual(values['telefono_contacto'],'')

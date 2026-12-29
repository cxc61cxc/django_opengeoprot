from datetime import date
from types import SimpleNamespace

from django.test import TestCase

from .models import Cerdesurb, Marca
from .views import assegna_numero_cdu, _progressivo_anno


def _pratica(tipo_pratica_id=7, prot_gen='123'):
    """Oggetto minimale: ad assegna_numero_cdu servono solo questi attributi."""
    return SimpleNamespace(tipo_pratica_id=tipo_pratica_id, prot_gen=prot_gen)


class NumerazioneCduTests(TestCase):
    """La numerazione del CDU e' posposta al momento della stampa."""

    def test_cdu_creato_senza_numero(self):
        cdu = Cerdesurb.objects.create(cdu_date=date.today())
        self.assertIsNone(cdu.cdu_number)

    def test_numero_assegnato_alla_prima_stampa(self):
        cdu = Cerdesurb.objects.create(cdu_date=date.today())

        numero = assegna_numero_cdu(cdu, _pratica())

        self.assertEqual(numero, 1)
        cdu.refresh_from_db()
        self.assertEqual(cdu.cdu_number, 1)

    def test_ristampa_non_cambia_il_numero(self):
        cdu = Cerdesurb.objects.create(cdu_date=date.today())
        primo = assegna_numero_cdu(cdu, _pratica())

        secondo = assegna_numero_cdu(cdu, _pratica())

        self.assertEqual(primo, secondo)
        cdu.refresh_from_db()
        self.assertEqual(cdu.cdu_number, primo)

    def test_progressivo_dipende_dall_anno(self):
        Cerdesurb.objects.create(cdu_date=date(2026, 5, 1), cdu_number=4)
        Cerdesurb.objects.create(cdu_date=date(2025, 5, 1), cdu_number=9)

        self.assertEqual(_progressivo_anno(2026), 5)
        self.assertEqual(_progressivo_anno(2025), 10)

    def test_le_informative_non_generano_progressivo(self):
        Cerdesurb.objects.create(cdu_date=date.today(), cdu_number=99, uso='Informativa')

        self.assertEqual(_progressivo_anno(date.today().year), 1)

    def test_informativa_numerata_col_protocollo(self):
        cdu = Cerdesurb.objects.create(cdu_date=date.today(), uso='Informativa')

        numero = assegna_numero_cdu(cdu, _pratica(tipo_pratica_id=3, prot_gen='456'))

        self.assertEqual(numero, 456)
        cdu.refresh_from_db()
        self.assertEqual(cdu.cdu_number, 456)


class AvvisoMarcheDaBolloTests(TestCase):
    """Il bollo va avvisato quando e' necessario ma non presente."""

    def test_bollo_necessario_per_gli_usi_normali(self):
        for uso in ('Atto', 'Altro'):
            cdu = Cerdesurb.objects.create(cdu_date=date.today(), uso=uso)
            self.assertTrue(cdu.bollo_necessario)
            self.assertTrue(cdu.bollo_mancante)

    def test_bollo_non_necessario_per_successione_e_informativa(self):
        for uso in ('Successione', 'Informativa'):
            cdu = Cerdesurb.objects.create(cdu_date=date.today(), uso=uso)
            self.assertFalse(cdu.bollo_necessario)
            self.assertFalse(cdu.bollo_mancante)
            self.assertTrue(cdu.bollo_assolto)

    def test_bollo_assolto_con_marca(self):
        cdu = Cerdesurb.objects.create(cdu_date=date.today(), uso='Atto')
        Marca.objects.create(cdu=cdu, marca='123456', data_marca=date.today())

        self.assertTrue(cdu.bollo_assolto)
        self.assertFalse(cdu.bollo_mancante)

    def test_bollo_assolto_con_iuv(self):
        cdu = Cerdesurb.objects.create(cdu_date=date.today(), uso='Atto')
        Marca.objects.create(cdu=cdu, iuv='123456789', data_iuv=date.today())

        self.assertTrue(cdu.bollo_assolto)

    def test_marcata_incompleta_non_assolve_il_bollo(self):
        cdu = Cerdesurb.objects.create(cdu_date=date.today(), uso='Atto')
        Marca.objects.create(cdu=cdu, marca='123456')  # manca la data

        self.assertFalse(cdu.bollo_assolto)
        self.assertTrue(cdu.bollo_mancante)

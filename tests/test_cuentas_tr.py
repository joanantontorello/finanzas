"""Las dos cuentas de Trade Republic (personal y conjunta) dan PDF iguales salvo el IBAN y los titulares.
Estos tests prueban el freno que impide importar el extracto de una en la otra. Datos inventados: sin tocar los de Joan."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import ingest  # noqa: E402
from parsers import detect  # noqa: E402

CUENTAS = {
    "Trade Republic": {"participacion": 1.0, "numeros": ["8711", "8702"]},
    "Conjunta TR": {"participacion": 0.5, "numeros": ["4411"]},
    "Conjunta": {"participacion": 0.5},  # la de Revolut: sin números
    "BBVA": {"participacion": 1.0},
}
IBAN_PERSONAL = "ES0000000000000000008711"
IBAN_CONJUNTA = "ES0000000000000000004411"


class CuentaDelExtracto(unittest.TestCase):
    def test_extracto_de_su_cuenta_pasa(self):
        self.assertIsNone(ingest.comprobar_numero("x.pdf", "Conjunta TR", IBAN_CONJUNTA, CUENTAS))
        self.assertIsNone(ingest.comprobar_numero("x.pdf", "Trade Republic", IBAN_PERSONAL, CUENTAS))

    def test_extracto_de_la_otra_cuenta_se_para(self):
        with self.assertRaises(ValueError) as e:
            ingest.comprobar_numero("x.pdf", "Trade Republic", IBAN_CONJUNTA, CUENTAS)
        self.assertIn("Conjunta TR", str(e.exception))
        with self.assertRaises(ValueError) as e:
            ingest.comprobar_numero("x.pdf", "Conjunta TR", IBAN_PERSONAL, CUENTAS)
        self.assertIn("Trade Republic", str(e.exception))

    def test_iban_desconocido_se_para(self):
        with self.assertRaises(ValueError):
            ingest.comprobar_numero("x.pdf", "Conjunta TR", "ES0000000000000000001234", CUENTAS)

    def test_cuenta_sin_numeros_acepta_un_iban_ajeno(self):
        self.assertIsNone(ingest.comprobar_numero("x.pdf", "BBVA", "ES0000000000000000001234", CUENTAS))

    def test_pdf_de_trade_republic_con_prefijo_de_la_conjunta_de_revolut_se_para(self):
        # «conjunta_» y «conjuntatr_» solo se distinguen por dos letras; la de Revolut no tiene números
        with self.assertRaises(ValueError) as e:
            ingest.comprobar_numero("conjunta_x.pdf", "Conjunta", IBAN_CONJUNTA, CUENTAS)
        self.assertIn("Conjunta TR", str(e.exception))

    def test_pdf_de_revolut_sin_iban_legible_pasa_en_su_cuenta(self):
        self.assertIsNone(ingest.comprobar_numero("conjunta_x.pdf", "Conjunta", None, CUENTAS))

    def test_sin_iban_en_una_cuenta_con_numeros_se_para(self):
        # el PDF de la conjunta de Revolut guardado como «conjuntatr_» no trae un IBAN legible: no se puede comprobar
        with self.assertRaises(ValueError):
            ingest.comprobar_numero("conjuntatr_x.pdf", "Conjunta TR", None, CUENTAS)

    def test_patrimonio_se_reconoce_por_la_cuenta_de_valores(self):
        self.assertEqual(ingest.cuenta_de_numero("0000008702", CUENTAS), "Trade Republic")
        self.assertEqual(ingest.cuenta_de_numero("0000004411", CUENTAS), "Conjunta TR")
        self.assertIsNone(ingest.cuenta_de_numero("0000001234", CUENTAS))
        self.assertIsNone(ingest.cuenta_de_numero(None, CUENTAS))


class PatrimonioNeto(unittest.TestCase):
    def test_solo_se_guarda_el_de_la_cuenta_personal(self):
        self.assertTrue(ingest.es_mi_cartera("0000008702", CUENTAS))

    def test_el_de_la_conjunta_no_se_guarda(self):
        self.assertFalse(ingest.es_mi_cartera("0000004411", CUENTAS))

    def test_uno_sin_numero_o_desconocido_no_se_guarda(self):
        self.assertFalse(ingest.es_mi_cartera(None, CUENTAS))
        self.assertFalse(ingest.es_mi_cartera("0000001234", CUENTAS))


class PrefijoDelFichero(unittest.TestCase):
    def test_conjuntatr_va_a_la_conjunta_de_trade_republic(self):
        self.assertEqual(detect("conjuntatr_2026-12-01_2026-12-18.pdf")[1], "Conjunta TR")

    def test_los_demas_prefijos_no_cambian(self):
        self.assertEqual(detect("conjunta_2026-12-01_2026-12-19.pdf")[1], "Conjunta")
        self.assertEqual(detect("traderepublic_2026-12-01_2026-12-19.pdf")[1], "Trade Republic")
        self.assertEqual(detect("revolut_2026-12-01_2026-12-19.pdf")[1], "Revolut")



class CorreccionAMano(unittest.TestCase):
    """`ingest.py set` recalcula la parte de Joan cuando el tipo cruza la línea de los traspasos, como al importar."""

    def setUp(self):
        import sqlite3
        from db import SCHEMA
        self.con = sqlite3.connect(":memory:")
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SCHEMA)
        self.con.execute("ALTER TABLE movimientos ADD COLUMN compensar INTEGER DEFAULT 0")  # como db.connect()

    def mov(self, cuenta, tipo, parte, concepto="x", compensar=0):
        cur = self.con.execute(
            "INSERT INTO movimientos (hash,cuenta,fecha,mes,concepto,importe,tipo,categoria,participacion,estado,compensar) "
            "VALUES (?,?,'2026-12-17','2026-12',?,-17.61,?,'x',?,'auto',?)",
            (f"h{cuenta}{tipo}{parte}{concepto}", cuenta, concepto, tipo, parte, compensar))
        return cur.lastrowid

    def parte(self, id_):
        return self.con.execute("SELECT participacion, compensar, estado FROM movimientos WHERE id=?", (id_,)).fetchone()

    def test_traspaso_de_la_conjunta_que_pasa_a_reembolso_cuenta_la_mitad(self):
        id_ = self.mov("Conjunta TR", "Traspaso", 1.0)
        ingest.set_manual(self.con, id_, "Reembolso", "Electricidad", cuentas=CUENTAS)
        self.assertEqual(self.parte(id_)["participacion"], 0.5)
        self.assertEqual(self.parte(id_)["estado"], "revisado")

    def test_gasto_de_la_conjunta_que_pasa_a_traspaso_cuenta_entero(self):
        id_ = self.mov("Conjunta TR", "Gasto", 0.5)
        ingest.set_manual(self.con, id_, "Traspaso", "Traspaso entre cuentas", cuentas=CUENTAS)
        self.assertEqual(self.parte(id_)["participacion"], 1.0)

    def test_sin_cruzar_la_linea_la_parte_no_cambia(self):
        id_ = self.mov("Conjunta TR", "Gasto", 1.0)  # una regla la dejó entera a propósito
        ingest.set_manual(self.con, id_, "Gasto", "Regalos", cuentas=CUENTAS)
        self.assertEqual(self.parte(id_)["participacion"], 1.0)

    def test_en_una_cuenta_propia_sigue_entero(self):
        id_ = self.mov("Trade Republic", "Traspaso", 1.0)
        ingest.set_manual(self.con, id_, "Gasto", "Regalos", cuentas=CUENTAS)
        self.assertEqual(self.parte(id_)["participacion"], 1.0)

    def test_un_id_que_no_existe_para(self):
        with self.assertRaises(ValueError):
            ingest.set_manual(self.con, 999, "Gasto", "Regalos", cuentas=CUENTAS)

    def test_ida_y_vuelta_recupera_la_parte_y_la_compensacion_de_la_regla(self):
        # como el alquiler a medias pagado desde la cuenta personal: la regla lo deja en 0,5 y compensado con Kate
        import re
        reglas = [{"id": "alquiler", "_re": re.compile("Nautante", re.I), "tipo": "Gasto", "categoria": "Alquiler",
                   "compensar": True}]
        id_ = self.mov("Trade Republic", "Gasto", 0.5, concepto="Outgoing transfer for Grupo Nautante", compensar=1)
        ingest.set_manual(self.con, id_, "Traspaso", "Traspaso entre cuentas", cuentas=CUENTAS, reglas=reglas, categorias={})
        self.assertEqual((self.parte(id_)["participacion"], self.parte(id_)["compensar"]), (1.0, 0))
        ingest.set_manual(self.con, id_, "Gasto", "Alquiler", cuentas=CUENTAS, reglas=reglas, categorias={})
        self.assertEqual((self.parte(id_)["participacion"], self.parte(id_)["compensar"]), (0.5, 1))

    def test_un_traspaso_siempre_cuenta_entero(self):
        id_ = self.mov("Conjunta", "Traspaso", 0.5)  # resto de datos antiguos
        ingest.set_manual(self.con, id_, "Traspaso", "Aportación de Kate", cuentas=CUENTAS)
        self.assertEqual(self.parte(id_)["participacion"], 1.0)


if __name__ == "__main__":
    unittest.main()

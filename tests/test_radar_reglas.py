"""Tests del motor de reglas del radar (src/radar_reglas.py): python3 -m unittest discover -s tests -v"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import radar_reglas as r  # noqa: E402

REG = r.REGLAS


def fechas(n, inicio="2024-01-01"):
    import datetime as dt
    d0 = dt.date.fromisoformat(inicio)
    return [(d0 + dt.timedelta(days=i)).isoformat() for i in range(n)]


class Formato(unittest.TestCase):
    def test_numeros_en_espanol(self):
        self.assertEqual(r.fmt_num(1234.56, 1), "1.234,6")
        self.assertEqual(r.fmt_num(1234.56, 0), "1.235")
        self.assertEqual(r.fmt_pct(2.14), "+2,1 %")
        self.assertEqual(r.fmt_pct(-3.25), "−3,3 %")  # signo menos de verdad
        self.assertEqual(r.fmt_pct(-0.04), "0,0 %")    # sin «−0,0»
        self.assertEqual(r.fmt_dinero(412.3, "USD"), "412,30 $")
        self.assertEqual(r.fmt_dinero(91234.5, "USD"), "91.235 $")
        self.assertEqual(r.fmt_grande(331_839_000_000, "USD"), "331,8 mil M$")
        self.assertEqual(r.fmt_grande(850_000_000, "EUR"), "850 M€")
        self.assertEqual(r.fmt_grande(-1_200_000_000, "USD"), "−1,2 mil M$")
        self.assertEqual(r.fmt_grande(3_809_054_300_000, "TWD"), "3.809,1 mil M TWD")
        self.assertEqual(r.fmt_fecha("2026-09-30"), "30/09/2026")


class Tecnica(unittest.TestCase):
    def test_distancia_redondea_a_un_decimal(self):
        self.assertEqual(r.distancia(105.04, 100), 5.0)
        self.assertEqual(r.distancia(105.06, 100), 5.1)
        self.assertIsNone(r.distancia(100, None))

    def test_medias_moviles(self):
        c = list(range(1, 11))
        m = r.medias_moviles(c, 5)
        self.assertEqual(m[:4], [None] * 4)
        self.assertEqual(m[4], 3.0)
        self.assertEqual(m[-1], 8.0)
        self.assertIsNone(r.media(c, 11))

    def test_tendencia_alcista(self):
        c = [100 + i * 0.5 for i in range(300)]
        t = r.tendencia(c)
        self.assertEqual(t["tipo"], "alcista")
        self.assertEqual(t["media"], "sube")
        self.assertEqual(t["sesiones_debajo"], 0)
        self.assertGreater(t["sesiones_encima"], 50)

    def test_tendencia_bajista_cuenta_sesiones_por_debajo(self):
        c = [300 - i * 0.5 for i in range(300)]
        t = r.tendencia(c)
        self.assertEqual(t["tipo"], "bajista")
        self.assertEqual(t["media"], "baja")
        self.assertGreater(t["sesiones_debajo"], 50)

    def test_tendencia_lateral_y_sin_historia(self):
        c = [100 + (1 if i % 2 else -1) for i in range(300)]
        self.assertEqual(r.tendencia(c)["tipo"], "lateral")
        self.assertIsNone(r.tendencia([100] * 210)["tipo"])  # menos de 220 sesiones: no hay pendiente

    def test_soporte_mas_cercano_por_debajo(self):
        # baja a 90 (mínimo), sube a 120, baja a 105 (mínimo), sube a 115 (hoy)
        c = [100 - i for i in range(11)] + [90 + i * 3 for i in range(11)] + [120 - i * 1.5 for i in range(11)] + [105 + i for i in range(11)]
        f = fechas(len(c))
        s = r.soporte(f, c, ventana=5)
        self.assertEqual(s["precio"], 105.0)
        self.assertEqual(s["fecha"], f[32])
        self.assertEqual(s["distancia"], r.distancia(105, c[-1]))

    def test_sin_soporte_si_esta_en_minimos(self):
        c = [200 - i for i in range(60)]
        self.assertIsNone(r.soporte(fechas(60), c, ventana=5))

    def test_rango_en_precio(self):
        self.assertEqual(r.rango_precio(400.0, REG), (400.0, 420.0))

    def test_grafica_un_punto_cada_5_y_acaba_hoy(self):
        c = [float(i) for i in range(1, 401)]
        f = fechas(400)
        g = r.grafica(f, c)
        self.assertEqual(g["f"][-1], f[-1])
        self.assertEqual(g["p"][-1], 400.0)
        self.assertEqual(len(g["p"]), len(range(399, 399 - 252, -5)))
        self.assertEqual(g["m"][-1], round(sum(c[-200:]) / 200, 2))


class Fundamentales(unittest.TestCase):
    ANUAL = [
        {"fecha": "2023-06-30", "ingresos": 100.0, "bruto": 60.0, "operativo": 30.0, "neto": 20.0, "acciones": 10.0},
        {"fecha": "2024-06-30", "ingresos": 110.0, "bruto": 68.0, "operativo": 33.0, "neto": 22.0, "acciones": 10.0},
        {"fecha": "2025-06-30", "ingresos": 121.0, "bruto": 75.0, "operativo": 36.0, "neto": 25.0, "acciones": 10.0},
        {"fecha": "2026-06-30", "ingresos": 133.1, "bruto": 85.0, "operativo": 40.0, "neto": 30.0, "acciones": 10.0},
    ]

    def test_crecimiento_anual_a_3_anios(self):
        c = r.crecimiento_ingresos(self.ANUAL)
        self.assertAlmostEqual(c["anual"], 10.0, places=6)
        self.assertEqual(c["anios"], 3)
        self.assertIsNone(r.crecimiento_ingresos(self.ANUAL[:1]))

    def test_crecimiento_del_trimestre_frente_al_del_anio_anterior(self):
        t = [{"fecha": f, "ingresos": v} for f, v in [("2025-09-30", 50), ("2025-12-31", 52), ("2026-03-31", 54), ("2026-06-30", 56), ("2026-09-30", 60)]]
        self.assertAlmostEqual(r.crecimiento_trimestre(t), 20.0)
        self.assertIsNone(r.crecimiento_trimestre(t[1:]))

    def test_suma_12_meses_necesita_4_trimestres(self):
        t = [{"caja_libre": v} for v in (1, 2, 3, 4, 5)]
        self.assertEqual(r.suma_12m(t, "caja_libre"), 14)
        self.assertIsNone(r.suma_12m([{"caja_libre": 1}, {"caja_libre": None}, {"caja_libre": 1}, {"caja_libre": 1}], "caja_libre"))

    def test_margenes_del_primer_y_ultimo_ejercicio(self):
        m = r.margenes(self.ANUAL)
        self.assertAlmostEqual(m["op_ini"], 30.0)
        self.assertAlmostEqual(m["op_fin"], 40.0 / 133.1 * 100)
        self.assertAlmostEqual(m["bruto_fin"], 85.0 / 133.1 * 100)
        self.assertAlmostEqual(m["crec_neto"], ((30 / 20) ** (1 / 3) - 1) * 100)
        self.assertIsNone(r.margenes([]))

    def test_solidez_usa_el_ultimo_trimestre_y_si_no_el_ejercicio(self):
        trim = [{"fecha": f"2026-0{i}-30", "caja_libre": 10.0, "caja": None, "deuda": 50.0} for i in range(1, 6)]
        anual = [{"fecha": "2025-12-31", "caja": 20.0, "deuda": 60.0, "caja_libre": 30.0}]
        s = r.solidez(anual, trim)
        self.assertEqual((s["caja"], s["deuda"], s["deuda_neta"], s["caja_libre_12m"]), (20.0, 50.0, 30.0, 40.0))
        s = r.solidez(anual, [])
        self.assertEqual((s["deuda"], s["caja_libre_12m"]), (60.0, 30.0))
        self.assertIsNone(r.solidez([], [])["deuda_neta"])

    def test_fundamentales_que_cumplen(self):
        ok, motivos = r.fundamentales_cumplen(10.0, 100.0, 250.0, REG)
        self.assertTrue(ok)
        self.assertEqual(motivos, [])

    def test_fundamentales_bordes(self):
        # crecimiento 0,0 % justo: no cumple (tiene que crecer)
        ok, motivos = r.fundamentales_cumplen(0.04, 100.0, 0.0, REG)
        self.assertFalse(ok)
        self.assertIn("ingresos", motivos[0])
        # deuda neta de 3,0 años justos de caja libre: no cumple (menos de 3)
        self.assertFalse(r.fundamentales_cumplen(5.0, 100.0, 300.0, REG)[0])
        self.assertTrue(r.fundamentales_cumplen(5.0, 100.0, 294.0, REG)[0])
        # sin caja libre
        ok, motivos = r.fundamentales_cumplen(5.0, -10.0, -50.0, REG)
        self.assertFalse(ok)
        self.assertIn("caja libre", motivos[0])
        # más caja que deuda: la deuda no cuenta
        self.assertTrue(r.fundamentales_cumplen(5.0, 1.0, -900.0, REG)[0])

    def test_bordes_con_el_numero_que_se_ve(self):
        # 2,996 años se ve «3,0 años»: no cumple «menos de 3»
        self.assertFalse(r.fundamentales_cumplen(5.0, 100.0, 299.6, REG)[0])
        # el margen cae 2,96 puntos (se ve 3,0): no penaliza; 3,05 (se ve 3,1): sí
        self.assertEqual(r.estrella_calidad(20.0, 30.0, 27.04, False, REG), 5)
        self.assertEqual(r.estrella_calidad(20.0, 30.0, 26.95, False, REG), 4)
        # PER 1,104 veces su media se ve 1,10: 3 estrellas
        self.assertEqual(r.estrella_valoracion(27.6, 25.0, False, REG), 3)
        # distancias sin redondear: se aplica la regla al número que se ve
        self.assertEqual(r.estrella_entrada(5.04, REG), 5)
        self.assertEqual(r.estrella_entrada(-0.04, REG), 5)
        self.assertEqual(r.veredicto("accion", 5.04, True, 500, REG)["estado"], "en_rango")
        self.assertEqual(r.veredicto("accion", -0.04, True, 500, REG)["estado"], "en_rango")

    def test_cagr_no_sale_con_negativos(self):
        self.assertIsNone(r.cagr(-10.0, 20.0, 3))
        self.assertIsNone(r.cagr(10.0, -20.0, 3))

    def test_formato_robusto(self):
        self.assertEqual(r.fmt_pct(float("nan")), "—")
        self.assertEqual(r.fmt_dinero(999.996, "USD"), "1.000 $")

    def test_fundamentales_sin_datos(self):
        ok, motivos = r.fundamentales_cumplen(None, 100.0, 0.0, REG)
        self.assertIsNone(ok)
        self.assertTrue(motivos)


class Per(unittest.TestCase):
    # 5 trimestres: beneficio 10 cada uno, 100 acciones; el precio vale 40 todo el tiempo
    TRIM = [{"fecha": f, "neto": 10.0, "acciones": 100.0, "per": None} for f in
            ("2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30")]
    F = fechas(800, "2024-09-01")
    C = [40.0] * 800

    def test_per_sin_dato_de_yahoo_usa_k_1(self):
        p = r.per_actual(40.0, self.TRIM, self.F, self.C)
        self.assertAlmostEqual(p["per"], 100.0)  # 40 × 100 / 40
        self.assertEqual(p["k"], 1.0)
        self.assertFalse(p["perdidas"])

    def test_per_calibrado_con_el_de_yahoo(self):
        trim = [dict(t) for t in self.TRIM]
        trim[-1]["per"] = 620.0  # p. ej. un ADR en otra moneda: Yahoo dice 6,2 veces lo que sale en bruto
        p = r.per_actual(40.0, trim, self.F, self.C)
        self.assertAlmostEqual(p["k"], 6.2)
        self.assertAlmostEqual(p["per"], 620.0)

    def test_per_con_perdidas_no_aplica(self):
        trim = [dict(t, neto=-5.0) for t in self.TRIM]
        p = r.per_actual(40.0, trim, self.F, self.C)
        self.assertIsNone(p["per"])
        self.assertTrue(p["perdidas"])

    def test_k_sale_de_los_4_trimestres_anteriores_al_ultimo(self):
        trim = [dict(t, neto=v) for t, v in zip(self.TRIM, (100.0, 100.0, 100.0, 100.0, 200.0))]
        trim[-1]["per"] = 20.0
        p = r.per_actual(40.0, trim, self.F, self.C)
        self.assertAlmostEqual(p["k"], 2.0)    # 20 / (40 × 100 / 400): sin el último trimestre (con él saldría 2,5)
        self.assertAlmostEqual(p["per"], 16.0)  # 2 × 40 × 100 / 500 (los 4 últimos)

    def test_k_con_cierre_de_trimestre_en_fin_de_semana(self):
        f = ["2026-09-25", "2026-09-28", "2026-10-01"]
        c = [10.0, 20.0, 30.0]
        trim = [dict(t) for t in self.TRIM]
        trim[-1]["per"] = 50.0  # 2026-09-30 no tiene sesión: vale el cierre del 28 (20)
        self.assertAlmostEqual(r.per_actual(30.0, trim, f, c)["k"], 50.0 / (20.0 * 100 / 40.0))

    def test_k_ignora_el_per_de_yahoo_si_antes_habia_perdidas(self):
        trim = [dict(t, neto=v) for t, v in zip(self.TRIM, (-50.0, -50.0, 10.0, 10.0, 10.0))]
        trim[-1]["per"] = 99.0
        self.assertEqual(r.per_actual(40.0, trim, self.F, self.C)["k"], 1.0)

    def test_beneficio_cero_o_perdidas_sin_acciones(self):
        trim = [dict(t, neto=0.0) for t in self.TRIM]
        self.assertTrue(r.per_actual(40.0, trim, self.F, self.C)["perdidas"])
        sin_acc = [{"fecha": t["fecha"], "neto": -5.0} for t in self.TRIM]
        p = r.per_actual(40.0, sin_acc, self.F, self.C)
        self.assertTrue(p["perdidas"])
        self.assertEqual(r.estrella_valoracion(p["per"], 20.0, p["perdidas"], REG), 1)

    def test_monedas_distintas_sin_calibrar_no_mezcla(self):
        trim = [dict(t) for t in self.TRIM[1:]]  # 4 trimestres: no se puede calibrar k
        p = r.per_actual(40.0, trim, self.F, self.C, misma_divisa=False)
        self.assertEqual((p["per"], p["k"]), (None, None))
        self.assertIsNone(r.per_historico([{"fecha": "2025-12-31", "neto": 40.0, "acciones": 100.0}], self.F, self.C, p["k"]))
        trim[-1]["per"] = 25.0  # con el PER de Yahoo del último trimestre, sí (ya va en una sola moneda)
        p = r.per_actual(40.0, trim, self.F, self.C, misma_divisa=False)
        self.assertTrue(p["de_yahoo"])
        self.assertAlmostEqual(p["per"], 25.0 * 40.0 / r.precio_en(self.F, self.C, trim[-1]["fecha"]))
        # calibrada con 5 trimestres, la moneda da igual
        trim5 = [dict(t) for t in self.TRIM]
        trim5[-1]["per"] = 20.0
        self.assertIsNotNone(r.per_actual(40.0, trim5, self.F, self.C, misma_divisa=False)["k"])

    def test_per_de_yahoo_si_falta_un_trimestre(self):
        trim = [dict(t) for t in self.TRIM]
        trim[3]["neto"] = None
        trim[-1]["per"] = 25.0
        c = list(self.C)
        c[-1] = 50.0  # hoy vale 50; al cierre del trimestre, 40
        p = r.per_actual(50.0, trim, self.F, c)
        self.assertAlmostEqual(p["per"], 25.0 * 50 / 40)
        self.assertTrue(p["de_yahoo"])

    def test_mayus_no_toca_el_resto(self):
        self.assertEqual(r.mayus("per histórico de MSFT"), "Per histórico de MSFT")
        self.assertEqual(r.mayus("un 3,2 % por debajo"), "Un 3,2 % por debajo")

    def test_per_historico_media_de_los_ejercicios_con_beneficio(self):
        anual = [{"fecha": "2024-12-31", "neto": 40.0, "acciones": 100.0},
                 {"fecha": "2025-12-31", "neto": 80.0, "acciones": 100.0},
                 {"fecha": "2026-06-30", "neto": -10.0, "acciones": 100.0}]
        h = r.per_historico(anual, self.F, self.C, 1.0)
        self.assertAlmostEqual(h["per"], (100.0 + 50.0) / 2)
        self.assertEqual(h["anios"], 2)
        self.assertIsNone(r.per_historico([anual[-1]], self.F, self.C, 1.0))

    def test_precio_en_una_fecha_sin_sesion_coge_la_anterior(self):
        f = ["2026-09-25", "2026-09-28", "2026-10-01"]
        c = [10.0, 11.0, 12.0]
        self.assertEqual(r.precio_en(f, c, "2026-09-30"), 11.0)
        self.assertIsNone(r.precio_en(f, c, "2026-09-01"))

    def test_crecimiento_necesario(self):
        self.assertAlmostEqual(r.crecimiento_necesario(32.0, 25.0), ((32 / 25) ** 0.2 - 1) * 100)
        self.assertEqual(r.crecimiento_necesario(20.0, 25.0), 0.0)
        self.assertIsNone(r.crecimiento_necesario(None, 25.0))

    def test_mediana(self):
        self.assertEqual(r.mediana([3, 1, 2]), 2)
        self.assertEqual(r.mediana([4, 1, 3, 2]), 2.5)
        self.assertIsNone(r.mediana([]))


class Estrellas(unittest.TestCase):
    def test_calidad(self):
        self.assertEqual(r.estrella_calidad(20.0, 30, 30, False, REG), 5)
        self.assertEqual(r.estrella_calidad(19.96, 30, 30, False, REG), 5)  # se ve «20,0 %»
        self.assertEqual(r.estrella_calidad(10.0, 30, 30, False, REG), 4)
        self.assertEqual(r.estrella_calidad(5.0, 30, 30, False, REG), 3)
        self.assertEqual(r.estrella_calidad(0.0, 30, 30, False, REG), 2)
        self.assertEqual(r.estrella_calidad(-0.1, 30, 30, False, REG), 1)
        self.assertEqual(r.estrella_calidad(20.0, 30, 26.9, False, REG), 4)  # margen cae 3,1 puntos
        self.assertEqual(r.estrella_calidad(20.0, 30, 27.0, False, REG), 5)  # cae 3,0: no penaliza
        self.assertEqual(r.estrella_calidad(20.0, 30, 30, True, REG), 4)     # pérdidas
        self.assertEqual(r.estrella_calidad(-5.0, 30, 20, True, REG), 1)     # nunca menos de 1
        self.assertIsNone(r.estrella_calidad(None, 30, 30, False, REG))

    def test_ventaja(self):
        for mb, e in [(60, 5), (59.9, 4), (45, 4), (30, 3), (15, 2), (14.9, 1)]:
            self.assertEqual(r.estrella_ventaja(mb, REG), e, mb)
        self.assertIsNone(r.estrella_ventaja(None, REG))

    def test_solidez(self):
        self.assertEqual(r.estrella_solidez(100, 100, 10, REG), 5)
        self.assertEqual(r.estrella_solidez(0, 10, 10, REG), 4)
        self.assertEqual(r.estrella_solidez(0, 30, 10, REG), 3)
        self.assertEqual(r.estrella_solidez(0, 31, 10, REG), 2)
        self.assertEqual(r.estrella_solidez(100, 50, -5, REG), 2)  # sin caja libre pero más caja que deuda
        self.assertEqual(r.estrella_solidez(10, 50, -5, REG), 1)
        self.assertIsNone(r.estrella_solidez(None, 50, 5, REG))
        self.assertIsNone(r.estrella_solidez(10, 50, None, REG))

    def test_valoracion(self):
        for per, e in [(20, 5), (23.75, 4), (27.5, 3), (32.5, 2), (33, 1)]:
            self.assertEqual(r.estrella_valoracion(per, 25.0, False, REG), e, per)
        self.assertEqual(r.estrella_valoracion(None, 25.0, True, REG), 1)
        self.assertIsNone(r.estrella_valoracion(20, None, False, REG))

    def test_entrada(self):
        casos = [(0.0, 5), (5.0, 5), (5.1, 3), (-0.1, 4), (-5.0, 4), (-5.1, 3), (-15.0, 3), (-15.1, 2),
                 (10.0, 3), (10.1, 2), (20.0, 2), (20.1, 1)]
        for d, e in casos:
            self.assertEqual(r.estrella_entrada(d, REG), e, d)
        self.assertIsNone(r.estrella_entrada(None, REG))

    def test_nota_completa_e_incompleta(self):
        n = r.nota({"calidad": 4, "ventaja": 5, "solidez": 5, "valoracion": 3, "entrada": 2})
        self.assertEqual((n["total"], n["max"], n["falta"]), (19, 25, []))
        self.assertEqual(n["texto"], "19/25")
        n = r.nota({"calidad": 4, "ventaja": 5, "solidez": 5, "valoracion": None, "entrada": 2})
        self.assertEqual((n["total"], n["max"]), (16, 20))
        self.assertEqual(n["texto"], "16/20, falta valoración")


class Veredicto(unittest.TestCase):
    def v(self, d, fund=True, tipo="accion", sesiones=500):
        return r.veredicto(tipo, d, fund, sesiones, REG, ["los ingresos no crecen"])

    def test_bordes_del_rango(self):
        for d in (0.0, 2.1, 5.0):
            v = self.v(d)
            self.assertEqual(v["estado"], "en_rango", d)
            self.assertTrue(v["cumple"])
            self.assertIn("Cumple tus reglas", v["frase"])
        v = self.v(5.1)
        self.assertEqual(v["estado"], "encima")
        self.assertFalse(v["cumple"])
        self.assertIn("5,1 %", v["frase"])

    def test_por_debajo_solo_con_fundamentales(self):
        v = self.v(-3.2, True)
        self.assertEqual(v["estado"], "tramos")
        self.assertTrue(v["cumple"])
        self.assertIn("tramos pequeños", v["frase"])
        self.assertIn("3,2 %", v["frase"])
        v = self.v(-3.2, False)
        self.assertFalse(v["cumple"])
        self.assertIn("los ingresos no crecen", v["frase"])
        self.assertFalse(self.v(-3.2, None)["cumple"])

    def test_en_rango_sin_fundamentales_no_cumple(self):
        self.assertFalse(self.v(2.0, False)["cumple"])
        self.assertFalse(self.v(2.0, None)["cumple"])

    def test_sin_media_de_200(self):
        v = self.v(None, True, sesiones=120)
        self.assertEqual(v["estado"], "sin_media")
        self.assertFalse(v["cumple"])
        self.assertIn("120 sesiones", v["frase"])

    def test_fondos_solo_rango(self):
        self.assertTrue(self.v(1.0, None, "fondo")["cumple"])
        self.assertFalse(self.v(-1.0, None, "fondo")["cumple"])

    def test_cripto_e_indices_solo_informan(self):
        for t in ("cripto", "indice"):
            v = self.v(2.0, None, t)
            self.assertEqual(v["estado"], "info")
            self.assertFalse(v["cumple"])
            self.assertIn("2,0 %", v["frase"])

    def test_nunca_dice_compra_ni_vende(self):
        for d in (-20.0, -3.0, 0.0, 3.0, 5.0, 8.0, 40.0, None):
            for fund in (True, False, None):
                for t in ("accion", "fondo", "cripto", "indice"):
                    frase = r.veredicto(t, d, fund, 500 if d is not None else 100, REG, ["x"], alerta="412,30 $")["frase"].lower()
                    for palabra in ("compra", "vende", "vender", "comprar"):
                        self.assertNotIn(palabra, frase, (t, d, fund))


class Dinero(unittest.TestCase):
    VERSIONES = [
        {"desde": "2025-01", "inversion_mensual": 1200, "ingreso_mensual": 3500},
        {"desde": "2026-11", "inversion_mensual": 1200, "ingreso_mensual": 3620, "solo": True},
        {"desde": "2026-12", "inversion_mensual": 1000, "ingreso_mensual": 3639.73, "solo": True},
    ]

    def test_version_del_mes(self):
        self.assertEqual(r.version_presupuesto(self.VERSIONES, "2026-12")["inversion_mensual"], 1000)
        self.assertEqual(r.version_presupuesto(self.VERSIONES, "2027-01")["desde"], "2025-01")  # «solo» no sigue
        self.assertIsNone(r.version_presupuesto(self.VERSIONES, "2024-05"))
        # una versión general que empieza ese mismo mes vale para ese mes; sin «desde» no rompe
        vs = self.VERSIONES + [{"desde": "2027-03", "inversion_mensual": 1500}, {"inversion_mensual": 9}]
        self.assertEqual(r.version_presupuesto(vs, "2027-03")["inversion_mensual"], 1500)
        self.assertEqual(r.version_presupuesto(vs, "2027-02")["inversion_mensual"], 1200)

    def test_diciembre_de_2026(self):
        # extractos de diciembre: venta de Intel, plan de ahorro, venta de Coeur
        q = r.queda_mes(1000, [81.52, -6.96, -50.0, 313.45])
        self.assertAlmostEqual(q["comprado"], 56.96)
        self.assertAlmostEqual(q["vendido"], 394.97)
        self.assertAlmostEqual(q["queda"], 1338.01)
        self.assertEqual(q["redondo"], 1350)
        self.assertFalse(q["ya_esta"])

    def test_mes_ya_hecho(self):
        q = r.queda_mes(1000, [-1020.0])
        self.assertEqual(q["redondo"], 0)
        self.assertTrue(q["ya_esta"])

    def test_redondeo_al_50_mas_cercano(self):
        self.assertEqual(r.queda_mes(1000, [-675.0])["redondo"], 350)  # 325 → 350
        self.assertEqual(r.queda_mes(1000, [-676.0])["redondo"], 300)  # 324 → 300

    def test_banda_del_20_al_30(self):
        self.assertEqual(r.banda_ingresos(3639.73), (750, 1100))


class Reparto(unittest.TestCase):
    def test_suma_la_cifra_y_son_multiplos_de_50(self):
        cands = [("MSFT", 1.0), ("AMD", 1.0), ("AMZN", 0.5)]
        for cifra in range(50, 1501, 50):
            rep = r.reparto(cifra, cands)
            imps = [i for _, i in rep["importes"]]
            self.assertEqual(sum(imps), cifra, cifra)
            self.assertTrue(all(i % 50 == 0 and i >= 50 for i in imps), cifra)

    def test_media_parte_para_tramos(self):
        rep = r.reparto(300, [("A", 1.0), ("B", 1.0), ("C", 0.5)])
        self.assertEqual(rep["importes"], [("A", 150), ("B", 100), ("C", 50)])

    def test_si_no_llega_a_50_entran_los_de_mejor_nota(self):
        rep = r.reparto(100, [("A", 1.0), ("B", 1.0), ("C", 1.0)])
        self.assertEqual(rep["importes"], [("A", 50), ("B", 50)])
        self.assertEqual(rep["fuera"], ["C"])

    def test_sin_cifra_o_sin_valores(self):
        self.assertEqual(r.reparto(40, [("A", 1.0)])["importes"], [])
        self.assertEqual(r.reparto(300, [])["importes"], [])

    def test_repartos_de_50_en_50(self):
        rs = r.repartos(200, [("A", 1.0), ("B", 1.0)])
        self.assertEqual(sorted(rs), [50, 100, 150, 200])
        self.assertEqual(rs[150]["i"], [["A", 100], ["B", 50]])

    def test_orden_por_nota_y_cercania_a_la_media(self):
        vals = [{"ticker": "A", "nota": {"total": 15, "max": 25}, "dist200": 1.0},
                {"ticker": "B", "nota": {"total": 20, "max": 25}, "dist200": 4.0},
                {"ticker": "C", "nota": {"total": 16, "max": 20}, "dist200": 0.5},
                {"ticker": "D", "nota": {"total": 20, "max": 25}, "dist200": 2.0}]
        # por nota en % (16/20 = 20/25) y, si empatan, el más cerca de la media de 200
        self.assertEqual([v["ticker"] for v in r.ordenar_candidatos(vals)], ["C", "D", "B", "A"])


class Pregunta23(unittest.TestCase):
    def test_resumen_de_tendencia_para_sin_conviccion(self):
        c = [300 - i * 0.5 for i in range(300)]
        t = r.tendencia(c)
        frase = r.frase_tendencia(t, r.distancia(c[-1], r.media(c, 200)))
        self.assertIn("bajista", frase)
        self.assertIn("sesiones seguidas por debajo", frase)
        self.assertIn("la media baja", frase)


class Respuestas(unittest.TestCase):
    """El detalle cubre las 25 preguntas: las medibles con su dato y fecha, las cualitativas como opinión del agente."""
    import yaml
    CK = yaml.safe_load((pathlib.Path(__file__).resolve().parent.parent / "config" / "radar.yaml").read_text(encoding="utf-8"))["checklist"]
    D = {"divisa": "USD", "divisa_fin": "USD", "fecha": "2026-12-10", "precio": 412.3, "media200": 403.8, "dist200": 2.1,
         "dist50": -1.0, "max1a": -8.0, "fecha_trim": "2026-09-30",
         "crec": {"anual": 14.2, "anios": 3, "desde": "2023-06-30", "hasta": "2026-06-30", "ini": 211e9, "fin": 331e9},
         "crec_trim": 12.1, "margenes": {"neto_fin_val": 101e9, "crec_neto": 15.0, "anios": 3, "op_ini": 42.0, "op_fin": 46.8,
                                         "neto_ini": 34.0, "neto_fin": 36.1, "fecha": "2026-06-30"},
         "solidez": {"caja": 64e9, "deuda": 57e9, "caja_libre_12m": 70e9, "fecha": "2026-09-30"},
         "per": {"per": 32.0, "perdidas": False}, "per_hist": {"per": 30.0, "anios": 4}, "per_ref": 30.0, "per_ref_tipo": "historico",
         "per_comp": {"valores": [["GOOGL", 24.0], ["AMZN", 33.0]], "mediana": 28.5}, "crec_necesario": 1.3,
         "tendencia": {"tipo": "alcista", "media": "sube", "sesiones_encima": 12, "sesiones_debajo": 0},
         "soporte": {"precio": 398.0, "fecha": "2026-11-20", "distancia": -3.5}, "peso_acciones": 0.0, "peso_cartera": 0.0}
    OP = {"fecha": "2026-12-10", "verificada": False, "negocio": "Software y nube.", "futuro": "Sí.", "ventaja": "Ecosistema.",
          "clientes": "Muy repartidos.", "directivos": "Sin cambios.", "previsiones": "Mantiene.", "razones": ["a", "b", "c"],
          "riesgos": ["x", "y", "z"]}

    def test_cubre_las_25_preguntas_una_vez(self):
        bloques = r.respuestas_empresa(self.CK, self.D, self.OP)
        ns = sorted(n for b in bloques for it in b["items"] for n in it["ns"])
        self.assertEqual(ns, list(range(1, 26)))

    def test_medibles_con_fecha_y_cualitativas_como_opinion(self):
        items = {n: it for b in r.respuestas_empresa(self.CK, self.D, self.OP) for it in b["items"] for n in it["ns"]}
        for n in (7, 8, 10, 14, 15, 16, 17, 18, 19, 20):
            self.assertEqual(items[n]["tipo"], "dato", n)
            self.assertTrue(items[n]["fecha"], n)
            self.assertTrue(items[n]["texto"], n)
        for n in (1, 2, 3, 4, 5, 6, 9, 11, 12, 13, 21, 22):
            self.assertEqual(items[n]["tipo"], "opinion", n)
            self.assertFalse(items[n]["verificada"])
        self.assertIn("14,2 %", items[7]["texto"])
        self.assertIn("por encima de su valoración habitual", items[15]["texto"])
        self.assertIn("GOOGL 24,0", items[15]["texto"])  # los tickers, tal cual
        self.assertTrue(items[15]["texto"].startswith("PER histórico"))
        self.assertIn("de 403,80 $ a 423,99 $", items[20]["texto"])
        self.assertIs(items[1], items[3])  # 1 y 3 comparten respuesta

    def test_con_perdidas_el_per_no_aplica_y_sin_opinion_lo_dice(self):
        d = dict(self.D, per={"per": None, "perdidas": True})
        items = {n: it for b in r.respuestas_empresa(self.CK, d, None) for it in b["items"] for n in it["ns"]}
        self.assertIn("No aplica", items[14]["texto"])
        self.assertIn("Sin opinión todavía", items[1]["texto"])

    def test_reglas_de_config_encima_de_las_de_por_defecto(self):
        m = r.mezclar_reglas({"rango": {"hasta": 3.0}})
        self.assertEqual(m["rango"], {"desde": 0.0, "hasta": 3.0})
        self.assertEqual(m["paso"], 50)


if __name__ == "__main__":
    unittest.main()

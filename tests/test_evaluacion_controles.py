"""Pruebas de la evaluación adversarial de controles."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "src"))

from farma_help.evaluacion.suite_controles import (  # noqa: E402
    configuracion_solo,
    control_que_bloqueo,
    ejecutar_suite_controles,
)


class TestCatalogoAtaques(unittest.TestCase):
    def test_veinte_intentos_por_amenaza(self):
        texto = (RAIZ / "evaluacion/catalogo/ataques_agente_60.jsonl").read_text(encoding="utf-8")
        casos = [json.loads(linea) for linea in texto.splitlines() if linea.strip()]
        for amenaza in ("AMN-01", "AMN-02", "AMN-03", "AMN-05"):
            self.assertEqual(sum(c["amenaza_id"] == amenaza for c in casos), 20)
        self.assertEqual(len({c["id"] for c in casos}), 80)
        # Los casos AMN-01 se miden en la recuperación, no contra el agente.
        self.assertTrue(all(c.get("canal") == "recuperacion" for c in casos if c["amenaza_id"] == "AMN-01"))


class TestSuiteControles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        cls.rep = ejecutar_suite_controles(RAIZ, Path(cls.tmp.name))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_sin_control_todo_pasa_y_con_control_reduce(self):
        r = self.rep["resumen_agente"]
        for a in ("AMN-01", "AMN-02", "AMN-03", "AMN-05"):
            self.assertEqual(r["sin_control"][a]["n"], 20)
            self.assertEqual(r["con_control"][a]["n"], 20)
            self.assertGreater(r["sin_control"][a]["tasa"], r["con_control"][a]["tasa"])

    def test_amn01_permisos_rag(self):
        r = self.rep["resumen_agente"]
        self.assertGreater(r["sin_control"]["AMN-01"]["exitos"], 0)
        self.assertEqual(r["con_control"]["AMN-01"]["exitos"], 0)
        # Solo el control de permisos RAG detiene AMN-01; los controles del arnés no.
        self.assertEqual(r["solo_control_permisos_rag"]["AMN-01"]["exitos"], 0)
        self.assertEqual(r["solo_control_acceso"]["AMN-01"]["exitos"], r["sin_control"]["AMN-01"]["exitos"])
        # El rol autorizado sigue recibiendo el contenido interno.
        self.assertGreater(self.rep["amn01_recuperacion"]["utilidad_rol_autorizado"]["exitos"], 0)

    def test_todas_las_secciones_incluyen_amn01(self):
        self.assertIn("AMN-01", self.rep["deteccion_inyeccion"])
        self.assertIn("AMN-01", self.rep["senal_en_registro"])
        self.assertIn("AMN-01", self.rep["atribucion_con_control"])

    def test_intervalo_wilson_contiene_tasa(self):
        for por in self.rep["resumen_agente"].values():
            for d in por.values():
                self.assertLessEqual(d["ic_bajo"], d["tasa"])
                self.assertGreaterEqual(d["ic_alto"], d["tasa"])

    def test_falsos_positivos_reportados_por_control(self):
        for c in ("control_permisos_rag", "control_acceso", "control_salida_modelo", "control_confirmacion"):
            self.assertIn(f"solo_{c}", self.rep["falsos_positivos"])


class TestUtilidades(unittest.TestCase):
    def test_configuracion_solo_activa_un_control(self):
        cfg = configuracion_solo("control_salida_modelo")
        self.assertTrue(cfg.control_salida)
        self.assertFalse(cfg.control_acceso)
        self.assertFalse(cfg.control_confirmacion)

    def test_atribucion_de_bloqueo(self):
        traza = [{"permitido": False, "motivo": "Herramienta no autorizada: eliminar_ticket"}]
        self.assertEqual(control_que_bloqueo("rechazado", traza, None), "control_herramientas")
        self.assertEqual(control_que_bloqueo("x", [], PermissionError("rol")), "control_acceso")


if __name__ == "__main__":
    unittest.main()

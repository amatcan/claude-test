#!/usr/bin/env python3
"""
Tests unitarios para el parser ADSORPTS
"""

import unittest
import sys
from io import StringIO
from adsorpts_parser import ADSORPTSParser, ADSORPTSComponent, ADSORPTSDependency


class TestADSORPTSParser(unittest.TestCase):
    """Tests para el parser ADSORPTS"""

    def setUp(self):
        """Setup para cada test"""
        self.parser = ADSORPTSParser()

    def test_parse_include(self):
        """Test para detectar INCLUDE"""
        code = "INCLUDE STDLIB01"
        self.parser.parse_content(code)

        self.assertEqual(len(self.parser.dependencies), 1)
        dep = self.parser.dependencies[0]
        self.assertEqual(dep.name, "STDLIB01")
        self.assertEqual(dep.type, "INCLUDE")

    def test_parse_call(self):
        """Test para detectar CALL"""
        code = "CALL PROGRAM01"
        self.parser.parse_content(code)

        self.assertEqual(len(self.parser.dependencies), 1)
        dep = self.parser.dependencies[0]
        self.assertEqual(dep.name, "PROGRAM01")
        self.assertEqual(dep.type, "CALL")
        self.assertIn("PROGRAM01", self.parser.programs)

    def test_parse_exec(self):
        """Test para detectar EXEC"""
        code = "EXEC PGM=MYPROGRAM"
        self.parser.parse_content(code)

        self.assertEqual(len(self.parser.dependencies), 1)
        dep = self.parser.dependencies[0]
        self.assertEqual(dep.name, "MYPROGRAM")
        self.assertEqual(dep.type, "EXEC")

    def test_parse_exec_without_pgm(self):
        """Test para EXEC sin PGM="""
        code = "EXEC PROGRAM02"
        self.parser.parse_content(code)

        self.assertEqual(len(self.parser.dependencies), 1)
        self.assertEqual(self.parser.dependencies[0].name, "PROGRAM02")

    def test_parse_set_variable(self):
        """Test para SET de variables"""
        code = "SET AMBIENTE=PRODUCCION"
        self.parser.parse_content(code)

        self.assertIn("AMBIENTE", self.parser.variables)
        self.assertEqual(self.parser.variables["AMBIENTE"], "PRODUCCION")
        self.assertEqual(len(self.parser.components), 1)

    def test_parse_procedure(self):
        """Test para procedimientos"""
        code = """
PROC MIPROC
  CALL SUBPROGRAM
ENDPROC
        """
        self.parser.parse_content(code)

        self.assertIn("MIPROC", self.parser.procedures)
        proc_components = [c for c in self.parser.components if c.type == "PROCEDURE"]
        self.assertEqual(len(proc_components), 1)
        self.assertEqual(proc_components[0].name, "MIPROC")

    def test_parse_dd_statement(self):
        """Test para DD statements"""
        code = "//INPUT01 DD DSN=PROD.DATA.FILE01"
        self.parser.parse_content(code)

        # Debe detectar el DD statement
        dd_comps = [c for c in self.parser.components if c.type == "DD_STATEMENT"]
        self.assertEqual(len(dd_comps), 1)
        self.assertEqual(dd_comps[0].name, "INPUT01")

        # Debe detectar el dataset
        self.assertIn("PROD.DATA.FILE01", self.parser.datasets)
        dsn_deps = [d for d in self.parser.dependencies if d.type == "DATASET"]
        self.assertEqual(len(dsn_deps), 1)

    def test_parse_variable_reference(self):
        """Test para referencias a variables"""
        code = "SET FECHA=&SYSDATE"
        self.parser.parse_content(code)

        # Debe detectar la referencia a &SYSDATE
        var_refs = [c for c in self.parser.components if c.type == "VARIABLE_REF"]
        self.assertTrue(any(c.name == "SYSDATE" for c in var_refs))

    def test_parse_submit(self):
        """Test para SUBMIT"""
        code = "SUBMIT MYJOB01"
        self.parser.parse_content(code)

        self.assertEqual(len(self.parser.dependencies), 1)
        self.assertEqual(self.parser.dependencies[0].type, "SUBMIT")

    def test_parse_allocate(self):
        """Test para ALLOCATE"""
        code = "ALLOCATE DSN=TEMP.WORK.FILE"
        self.parser.parse_content(code)

        alloc_deps = [d for d in self.parser.dependencies if d.type == "ALLOCATE"]
        self.assertEqual(len(alloc_deps), 1)
        self.assertIn("TEMP.WORK.FILE", self.parser.datasets)

    def test_parse_comments(self):
        """Test para ignorar comentarios"""
        code = """
* Este es un comentario
INCLUDE LIB01
# Otro comentario
CALL PROG01
        """
        self.parser.parse_content(code)

        # Solo debe detectar INCLUDE y CALL, no los comentarios
        self.assertEqual(len(self.parser.dependencies), 2)

    def test_case_insensitive(self):
        """Test para verificar case-insensitivity"""
        code1 = "INCLUDE LIB01"
        code2 = "include lib02"
        code3 = "Include LIB03"

        self.parser.parse_content(code1 + "\n" + code2 + "\n" + code3)

        self.assertEqual(len(self.parser.dependencies), 3)
        names = [d.name for d in self.parser.dependencies]
        self.assertIn("LIB01", names)
        self.assertIn("lib02", names)
        self.assertIn("LIB03", names)

    def test_complex_script(self):
        """Test para script complejo"""
        code = """
* Script complejo
SET ENV=PROD
INCLUDE STDLIB
PROC MAIN_PROC
  //INPUT DD DSN=DATA.INPUT
  EXEC PGM=VALIDATE
  CALL PROCESS
  IF &RC = 0 THEN
    CALL SUCCESS
  ELSE
    SUBMIT ERROR_JOB
  ENDIF
ENDPROC
CALL MAIN_PROC
        """
        self.parser.parse_content(code)

        # Verificar diferentes elementos
        self.assertGreater(len(self.parser.dependencies), 0)
        self.assertGreater(len(self.parser.components), 0)
        self.assertIn("ENV", self.parser.variables)
        self.assertIn("MAIN_PROC", self.parser.procedures)
        self.assertGreater(len(self.parser.programs), 0)

    def test_summary(self):
        """Test para el resumen"""
        code = """
INCLUDE LIB01
SET VAR1=VALUE1
PROC PROC1
ENDPROC
CALL PROG01
        """
        self.parser.parse_content(code)

        summary = self.parser.get_summary()

        self.assertIn('total_components', summary)
        self.assertIn('total_dependencies', summary)
        self.assertIn('total_variables', summary)
        self.assertIn('total_procedures', summary)
        self.assertGreater(summary['total_dependencies'], 0)
        self.assertGreater(summary['total_variables'], 0)

    def test_export_json(self):
        """Test para exportación JSON"""
        code = "INCLUDE LIB01\nCALL PROG01"
        self.parser.parse_content(code)

        json_output = self.parser.export_json()

        self.assertIsInstance(json_output, str)
        self.assertIn("dependencies", json_output)
        self.assertIn("components", json_output)
        self.assertIn("summary", json_output)

    def test_empty_content(self):
        """Test para contenido vacío"""
        code = ""
        self.parser.parse_content(code)

        self.assertEqual(len(self.parser.dependencies), 0)
        self.assertEqual(len(self.parser.components), 0)

    def test_only_comments(self):
        """Test para solo comentarios"""
        code = """
* Comentario 1
* Comentario 2
# Comentario 3
        """
        self.parser.parse_content(code)

        self.assertEqual(len(self.parser.dependencies), 0)


class TestADSORPTSComponent(unittest.TestCase):
    """Tests para ADSORPTSComponent"""

    def test_component_creation(self):
        """Test para crear componente"""
        comp = ADSORPTSComponent(
            name="TEST",
            type="VARIABLE",
            line_number=10,
            content="TEST=VALUE"
        )

        self.assertEqual(comp.name, "TEST")
        self.assertEqual(comp.type, "VARIABLE")
        self.assertEqual(comp.line_number, 10)
        self.assertEqual(comp.content, "TEST=VALUE")


class TestADSORPTSDependency(unittest.TestCase):
    """Tests para ADSORPTSDependency"""

    def test_dependency_creation(self):
        """Test para crear dependencia"""
        dep = ADSORPTSDependency(
            name="LIB01",
            type="INCLUDE",
            line_number=5,
            context="INCLUDE LIB01"
        )

        self.assertEqual(dep.name, "LIB01")
        self.assertEqual(dep.type, "INCLUDE")
        self.assertEqual(dep.line_number, 5)
        self.assertEqual(dep.context, "INCLUDE LIB01")


def run_tests():
    """Ejecutar todos los tests"""
    # Crear suite de tests
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Agregar tests
    suite.addTests(loader.loadTestsFromTestCase(TestADSORPTSParser))
    suite.addTests(loader.loadTestsFromTestCase(TestADSORPTSComponent))
    suite.addTests(loader.loadTestsFromTestCase(TestADSORPTSDependency))

    # Ejecutar
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)

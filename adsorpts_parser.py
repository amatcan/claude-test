#!/usr/bin/env python3
"""
ADSORPTS Parser - Parser para código ADSORPTS de mainframe IBM
Detecta dependencias y componentes en scripts ADSORPTS
"""

import re
import sys
import argparse
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass, field
from pathlib import Path
import json


@dataclass
class ADSORPTSComponent:
    """Representa un componente del código ADSORPTS"""
    name: str
    type: str
    line_number: int
    content: str = ""
    attributes: Dict[str, str] = field(default_factory=dict)


@dataclass
class ADSORPTSDependency:
    """Representa una dependencia en el código ADSORPTS"""
    name: str
    type: str  # INCLUDE, CALL, EXEC, FILE, etc.
    line_number: int
    context: str = ""


class ADSORPTSParser:
    """Parser principal para código ADSORPTS"""

    def __init__(self):
        self.components: List[ADSORPTSComponent] = []
        self.dependencies: List[ADSORPTSDependency] = []
        self.variables: Dict[str, str] = {}
        self.procedures: List[str] = []
        self.datasets: Set[str] = set()
        self.programs: Set[str] = set()
        self.current_line = 0

        # Patrones de regex para detectar elementos ADSORPTS
        self.patterns = {
            # Comandos y directivas
            'include': re.compile(r'^\s*INCLUDE\s+([A-Z0-9_@#$]+)', re.IGNORECASE),
            'call': re.compile(r'^\s*CALL\s+([A-Z0-9_@#$]+)', re.IGNORECASE),
            'exec': re.compile(r'^\s*EXEC\s+(?:PGM=)?([A-Z0-9_@#$]+)', re.IGNORECASE),
            'proc': re.compile(r'^\s*PROC\s+([A-Z0-9_@#$]+)?', re.IGNORECASE),
            'endproc': re.compile(r'^\s*ENDPROC', re.IGNORECASE),

            # Variables y asignaciones
            'set_var': re.compile(r'^\s*SET\s+([A-Z0-9_]+)\s*=\s*(.+)', re.IGNORECASE),
            'variable': re.compile(r'&([A-Z0-9_]+)', re.IGNORECASE),

            # Datasets y archivos
            'dd_statement': re.compile(r'^\s*//([A-Z0-9_]+)\s+DD\s+', re.IGNORECASE),
            'dsn': re.compile(r'DSN=([A-Z0-9._()@#$]+)', re.IGNORECASE),

            # Comandos de sistema
            'submit': re.compile(r'^\s*SUBMIT\s+(.+)', re.IGNORECASE),
            'run': re.compile(r'^\s*RUN\s+([A-Z0-9_@#$]+)', re.IGNORECASE),

            # Comentarios
            'comment': re.compile(r'^\s*[*#](.*)'),
            'inline_comment': re.compile(r'//\*(.*)'),

            # Condicionales y control de flujo
            'if': re.compile(r'^\s*IF\s+(.+)\s+THEN', re.IGNORECASE),
            'else': re.compile(r'^\s*ELSE', re.IGNORECASE),
            'endif': re.compile(r'^\s*ENDIF', re.IGNORECASE),
            'do': re.compile(r'^\s*DO\s+(.+)', re.IGNORECASE),
            'enddo': re.compile(r'^\s*ENDDO', re.IGNORECASE),

            # Operaciones de archivo
            'allocate': re.compile(r'^\s*ALLOCATE\s+(.+)', re.IGNORECASE),
            'free': re.compile(r'^\s*FREE\s+(.+)', re.IGNORECASE),
        }

    def parse_file(self, file_path: str) -> None:
        """Parse un archivo ADSORPTS"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                self.parse_content(f.read(), file_path)
        except Exception as e:
            print(f"Error leyendo archivo {file_path}: {e}", file=sys.stderr)

    def parse_content(self, content: str, source_name: str = "stdin") -> None:
        """Parse el contenido de un script ADSORPTS"""
        lines = content.split('\n')
        self.current_line = 0
        in_proc = False
        proc_name = None

        for line_num, line in enumerate(lines, 1):
            self.current_line = line_num
            original_line = line

            # Eliminar espacios al final
            line = line.rstrip()

            # Saltar líneas vacías
            if not line.strip():
                continue

            # Comentarios
            if self.patterns['comment'].match(line):
                continue

            # INCLUDE - Dependencia de inclusión
            match = self.patterns['include'].match(line)
            if match:
                include_name = match.group(1)
                self.add_dependency(include_name, 'INCLUDE', line_num, line)
                continue

            # CALL - Llamada a programa
            match = self.patterns['call'].match(line)
            if match:
                program_name = match.group(1)
                self.add_dependency(program_name, 'CALL', line_num, line)
                self.programs.add(program_name)
                continue

            # EXEC - Ejecución de programa
            match = self.patterns['exec'].match(line)
            if match:
                program_name = match.group(1)
                self.add_dependency(program_name, 'EXEC', line_num, line)
                self.programs.add(program_name)
                continue

            # PROC - Inicio de procedimiento
            match = self.patterns['proc'].match(line)
            if match:
                proc_name = match.group(1) if match.group(1) else f"PROC_{line_num}"
                in_proc = True
                self.procedures.append(proc_name)
                self.add_component(proc_name, 'PROCEDURE', line_num, line)
                continue

            # ENDPROC - Fin de procedimiento
            if self.patterns['endproc'].match(line):
                in_proc = False
                proc_name = None
                continue

            # SET - Asignación de variable
            match = self.patterns['set_var'].match(line)
            if match:
                var_name = match.group(1)
                var_value = match.group(2).strip()
                self.variables[var_name] = var_value
                self.add_component(var_name, 'VARIABLE', line_num, f"{var_name}={var_value}")
                # Buscar referencias a variables en el valor
                var_refs = self.patterns['variable'].findall(var_value)
                for ref_name in var_refs:
                    if ref_name not in self.variables:
                        self.add_component(ref_name, 'VARIABLE_REF', line_num, line)
                continue

            # DD Statement - Definición de dataset
            match = self.patterns['dd_statement'].match(line)
            if match:
                dd_name = match.group(1)
                # Buscar DSN en la misma línea
                dsn_match = self.patterns['dsn'].search(line)
                if dsn_match:
                    dsn_name = dsn_match.group(1)
                    self.datasets.add(dsn_name)
                    self.add_dependency(dsn_name, 'DATASET', line_num, line)
                self.add_component(dd_name, 'DD_STATEMENT', line_num, line)
                continue

            # SUBMIT - Envío de job
            match = self.patterns['submit'].match(line)
            if match:
                submit_target = match.group(1).strip()
                self.add_dependency(submit_target, 'SUBMIT', line_num, line)
                continue

            # RUN - Ejecución
            match = self.patterns['run'].match(line)
            if match:
                run_target = match.group(1)
                self.add_dependency(run_target, 'RUN', line_num, line)
                continue

            # ALLOCATE - Asignación de recursos
            match = self.patterns['allocate'].match(line)
            if match:
                alloc_params = match.group(1)
                dsn_match = self.patterns['dsn'].search(alloc_params)
                if dsn_match:
                    dsn_name = dsn_match.group(1)
                    self.datasets.add(dsn_name)
                    self.add_dependency(dsn_name, 'ALLOCATE', line_num, line)
                continue

            # FREE - Liberación de recursos
            match = self.patterns['free'].match(line)
            if match:
                free_target = match.group(1).strip()
                self.add_component(free_target, 'FREE', line_num, line)
                continue

            # Buscar referencias a variables en cualquier línea
            var_matches = self.patterns['variable'].findall(line)
            for var_name in var_matches:
                if var_name not in self.variables:
                    self.add_component(var_name, 'VARIABLE_REF', line_num, line)

    def add_dependency(self, name: str, dep_type: str, line_num: int, context: str) -> None:
        """Agrega una dependencia detectada"""
        dependency = ADSORPTSDependency(
            name=name,
            type=dep_type,
            line_number=line_num,
            context=context.strip()
        )
        self.dependencies.append(dependency)

    def add_component(self, name: str, comp_type: str, line_num: int, content: str) -> None:
        """Agrega un componente detectado"""
        component = ADSORPTSComponent(
            name=name,
            type=comp_type,
            line_number=line_num,
            content=content.strip()
        )
        self.components.append(component)

    def get_summary(self) -> Dict:
        """Retorna un resumen del análisis"""
        return {
            'total_components': len(self.components),
            'total_dependencies': len(self.dependencies),
            'total_variables': len(self.variables),
            'total_procedures': len(self.procedures),
            'total_datasets': len(self.datasets),
            'total_programs': len(self.programs),
            'components_by_type': self._count_by_type(self.components),
            'dependencies_by_type': self._count_by_type(self.dependencies),
        }

    def _count_by_type(self, items: List) -> Dict[str, int]:
        """Cuenta elementos por tipo"""
        counts = {}
        for item in items:
            counts[item.type] = counts.get(item.type, 0) + 1
        return counts

    def print_report(self, detailed: bool = False) -> None:
        """Imprime un reporte del análisis"""
        print("=" * 80)
        print("REPORTE DE ANÁLISIS ADSORPTS")
        print("=" * 80)

        summary = self.get_summary()

        print("\n📊 RESUMEN:")
        print(f"  • Total de componentes: {summary['total_components']}")
        print(f"  • Total de dependencias: {summary['total_dependencies']}")
        print(f"  • Variables: {summary['total_variables']}")
        print(f"  • Procedimientos: {summary['total_procedures']}")
        print(f"  • Datasets: {summary['total_datasets']}")
        print(f"  • Programas: {summary['total_programs']}")

        # Dependencias
        if self.dependencies:
            print("\n🔗 DEPENDENCIAS:")
            dep_by_type = summary['dependencies_by_type']
            for dep_type, count in sorted(dep_by_type.items()):
                print(f"\n  {dep_type} ({count}):")
                deps_of_type = [d for d in self.dependencies if d.type == dep_type]
                for dep in sorted(deps_of_type, key=lambda x: x.line_number):
                    print(f"    - {dep.name} (línea {dep.line_number})")
                    if detailed:
                        print(f"      {dep.context}")

        # Componentes
        if self.components and detailed:
            print("\n🧩 COMPONENTES:")
            comp_by_type = summary['components_by_type']
            for comp_type, count in sorted(comp_by_type.items()):
                print(f"\n  {comp_type} ({count}):")
                comps_of_type = [c for c in self.components if c.type == comp_type]
                for comp in sorted(comps_of_type, key=lambda x: x.line_number):
                    print(f"    - {comp.name} (línea {comp.line_number})")
                    if comp.content:
                        print(f"      {comp.content}")

        # Variables
        if self.variables:
            print("\n📝 VARIABLES:")
            for var_name, var_value in sorted(self.variables.items()):
                print(f"  • {var_name} = {var_value}")

        # Procedimientos
        if self.procedures:
            print("\n⚙️  PROCEDIMIENTOS:")
            for proc in self.procedures:
                print(f"  • {proc}")

        # Datasets
        if self.datasets:
            print("\n💾 DATASETS:")
            for ds in sorted(self.datasets):
                print(f"  • {ds}")

        # Programas
        if self.programs:
            print("\n🖥️  PROGRAMAS:")
            for prog in sorted(self.programs):
                print(f"  • {prog}")

        print("\n" + "=" * 80)

    def export_json(self, output_file: str = None) -> str:
        """Exporta el análisis a formato JSON"""
        data = {
            'summary': self.get_summary(),
            'dependencies': [
                {
                    'name': d.name,
                    'type': d.type,
                    'line_number': d.line_number,
                    'context': d.context
                }
                for d in self.dependencies
            ],
            'components': [
                {
                    'name': c.name,
                    'type': c.type,
                    'line_number': c.line_number,
                    'content': c.content
                }
                for c in self.components
            ],
            'variables': self.variables,
            'procedures': self.procedures,
            'datasets': list(self.datasets),
            'programs': list(self.programs)
        }

        json_output = json.dumps(data, indent=2, ensure_ascii=False)

        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(json_output)
            print(f"Análisis exportado a: {output_file}")

        return json_output


def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description='Parser de código ADSORPTS de mainframe IBM',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  %(prog)s script.adsorpts
  %(prog)s script.adsorpts --detailed
  %(prog)s script.adsorpts --json output.json
  cat script.adsorpts | %(prog)s --stdin
        """
    )

    parser.add_argument(
        'file',
        nargs='?',
        help='Archivo ADSORPTS a analizar'
    )

    parser.add_argument(
        '--stdin',
        action='store_true',
        help='Leer desde entrada estándar'
    )

    parser.add_argument(
        '--detailed',
        action='store_true',
        help='Mostrar reporte detallado'
    )

    parser.add_argument(
        '--json',
        metavar='FILE',
        help='Exportar resultado a archivo JSON'
    )

    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 1.0.0'
    )

    args = parser.parse_args()

    # Validar argumentos
    if not args.stdin and not args.file:
        parser.error("Se requiere especificar un archivo o usar --stdin")

    # Crear parser
    adsorpts_parser = ADSORPTSParser()

    # Leer y analizar
    if args.stdin:
        content = sys.stdin.read()
        adsorpts_parser.parse_content(content, "stdin")
    else:
        if not Path(args.file).exists():
            print(f"Error: El archivo '{args.file}' no existe", file=sys.stderr)
            sys.exit(1)
        adsorpts_parser.parse_file(args.file)

    # Mostrar reporte
    if not args.json or args.detailed:
        adsorpts_parser.print_report(detailed=args.detailed)

    # Exportar JSON si se solicita
    if args.json:
        adsorpts_parser.export_json(args.json)


if __name__ == '__main__':
    main()

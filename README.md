# ADSORPTS Parser

Parser completo para código ADSORPTS de mainframe IBM. Detecta automáticamente dependencias, componentes y estructura del código.

## 🚀 Características

- ✅ **Análisis completo de código ADSORPTS**
- ✅ **Detección de dependencias** (INCLUDE, CALL, EXEC)
- ✅ **Identificación de componentes** (procedimientos, variables, datasets)
- ✅ **Reconocimiento de datasets y archivos**
- ✅ **Análisis de referencias a programas**
- ✅ **Exportación a formato JSON**
- ✅ **Reportes detallados**
- ✅ **Soporte para entrada estándar (pipes)**

## 📋 Requisitos

- Python 3.7+
- No requiere dependencias externas

## 🔧 Instalación

```bash
# Clonar o descargar el archivo
chmod +x adsorpts_parser.py
```

## 💡 Uso

### Análisis básico

```bash
python adsorpts_parser.py script.adsorpts
```

### Análisis detallado

```bash
python adsorpts_parser.py script.adsorpts --detailed
```

### Exportar a JSON

```bash
python adsorpts_parser.py script.adsorpts --json resultado.json
```

### Leer desde entrada estándar

```bash
cat script.adsorpts | python adsorpts_parser.py --stdin
```

### Combinación de opciones

```bash
python adsorpts_parser.py script.adsorpts --detailed --json output.json
```

## 📊 Tipos de elementos detectados

### Dependencias

- **INCLUDE**: Inclusión de librerías
- **CALL**: Llamadas a programas
- **EXEC**: Ejecución de programas
- **DATASET**: Referencias a datasets
- **SUBMIT**: Envío de jobs
- **RUN**: Ejecución de comandos
- **ALLOCATE**: Asignación de recursos

### Componentes

- **PROCEDURE**: Procedimientos definidos
- **VARIABLE**: Variables y sus valores
- **DD_STATEMENT**: Declaraciones DD
- **VARIABLE_REF**: Referencias a variables
- **FREE**: Liberación de recursos

## 📖 Ejemplo de uso

Dado el siguiente código ADSORPTS:

```adsorpts
SET AMBIENTE=PRODUCCION
INCLUDE STDLIB01

PROC PROCESO_PRINCIPAL
  //INPUT01 DD DSN=PROD.DATA.INPUT
  EXEC PGM=VALIDA01
  CALL TRANSF01
ENDPROC

CALL PROCESO_PRINCIPAL
```

El parser detectará:

- **Variables**: AMBIENTE=PRODUCCION
- **Dependencias**: STDLIB01 (INCLUDE), VALIDA01 (EXEC), TRANSF01 (CALL)
- **Procedimientos**: PROCESO_PRINCIPAL
- **Datasets**: PROD.DATA.INPUT
- **Componentes DD**: INPUT01

## 📄 Formato de salida JSON

```json
{
  "summary": {
    "total_components": 10,
    "total_dependencies": 5,
    "total_variables": 3,
    "total_procedures": 2,
    "total_datasets": 4,
    "total_programs": 3
  },
  "dependencies": [
    {
      "name": "STDLIB01",
      "type": "INCLUDE",
      "line_number": 5,
      "context": "INCLUDE STDLIB01"
    }
  ],
  "components": [...],
  "variables": {...},
  "procedures": [...],
  "datasets": [...],
  "programs": [...]
}
```

## 🎯 Patrones reconocidos

El parser reconoce los siguientes patrones de ADSORPTS:

- Comandos: `INCLUDE`, `CALL`, `EXEC`, `SUBMIT`, `RUN`
- Procedimientos: `PROC` ... `ENDPROC`
- Variables: `SET variable=valor`, referencias con `&variable`
- Datasets: `DD DSN=nombre.dataset`
- Control de flujo: `IF ... THEN ... ELSE ... ENDIF`
- Gestión de recursos: `ALLOCATE`, `FREE`
- Comentarios: líneas que comienzan con `*` o `#`

## 🔍 Casos de uso

1. **Análisis de dependencias**: Identificar qué programas y librerías utiliza un script
2. **Documentación automática**: Generar documentación de scripts ADSORPTS
3. **Migración**: Entender la estructura antes de migrar a otros sistemas
4. **Auditoría**: Revisar qué datasets y recursos utiliza un script
5. **Integración**: Exportar a JSON para integrar con otras herramientas

## ⚙️ Opciones de línea de comandos

```
usage: adsorpts_parser.py [-h] [--stdin] [--detailed] [--json FILE] [--version] [file]

positional arguments:
  file         Archivo ADSORPTS a analizar

optional arguments:
  -h, --help   Mostrar ayuda
  --stdin      Leer desde entrada estándar
  --detailed   Mostrar reporte detallado con contenido
  --json FILE  Exportar resultado a archivo JSON
  --version    Mostrar versión
```

## 📝 Notas

- El parser es tolerante a diferentes estilos de formato
- Las búsquedas son case-insensitive
- Soporta variables del sistema como `&SYSDATE`
- Compatible con sintaxis JCL embebida

## 🤝 Contribuciones

Este parser puede extenderse para soportar:
- Más comandos específicos de ADSORPTS
- Análisis de sintaxis más profundo
- Validación de estructura
- Generación de grafos de dependencias

## 📜 Licencia

Este código es de uso libre para proyectos personales y comerciales.

## 👤 Autor

Creado para análisis de código mainframe IBM ADSORPTS.

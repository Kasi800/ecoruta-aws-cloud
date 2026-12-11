import sys
import dynamodb_manager as ddb
import rds_manager as rds
import integracion_datos as integracion


def paso(numero, titulo, descripcion):
    print("\n" + "=" * 88)
    print(f"PASO {numero}: {titulo}")
    print(f"QUÉ HACE: {descripcion}")
    print("-" * 88)


def main():
    try:
        # BLOQUE 1: AMAZON DYNAMODB
        paso(1, "DYNAMODB - CREACIÓN DE 3 TABLAS (SIN ÍNDICE, LSI Y GSI)",
             "Crea EcoRuta_Zonas (sin índices), EcoRuta_LecturasIoT (con LSI) y EcoRuta_Rutas (con GSI).")
        ddb.crear_tablas_dynamodb()

        paso(2, "DYNAMODB - INSERCIÓN DE 3 REGISTROS POR TABLA",
             "Inserta 3 ítems iniciales tipados en cada una de las 3 tablas de DynamoDB.")
        ddb.insertar_tres_registros_por_tabla()

        paso(3, "DYNAMODB - CRUD BÁSICO (OBTENER, ACTUALIZAR Y ELIMINAR 1 REGISTRO)",
             "Lee por clave primaria, modifica atributos con UpdateExpression y elimina 1 registro por tabla.")
        ddb.crud_individual_por_tabla()

        paso(4, "DYNAMODB - OBTENER TODOS LOS REGISTROS DE CADA TABLA",
             "Ejecuta un barrido completo (Scan) para mostrar el estado actual de las 3 tablas.")
        ddb.obtener_todos_los_registros()

        paso(5, "DYNAMODB - FILTRADO CON SCAN Y CONSULTA CON ÍNDICE GLOBAL (GSI)",
             "Filtra con Scan en Zonas/IoT y usa Query sobre el índice 'GSI_Barrio_CO2' en Rutas.")
        ddb.filtrado_scan_y_gsi()

        paso(6, "DYNAMODB - ELIMINACIÓN CONDICIONAL (USANDO GSI EN TABLA GLOBAL)",
             "Elimina registros verificando ConditionExpression y localizando candidatos vía GSI.")
        ddb.eliminacion_condicional_con_gsi()

        paso(7, "DYNAMODB - CONSULTAS CON MÚLTIPLES FILTROS COMBINADOS",
             "Aplica condiciones compuestas (AND) sobre múltiples atributos en las 3 tablas.")
        ddb.consultas_multiples_filtros()

        paso(8, "DYNAMODB - EJECUCIÓN DE SENTENCIAS PARTIQL",
             "Consulta las 3 tablas utilizando lenguaje SQL-compatible (PartiQL execute_statement).")
        ddb.ejecutar_partiql_en_tres_tablas()

        # BLOQUE 2: AMAZON RDS (MYSQL)
        paso(9, "AMAZON RDS (MYSQL) - CREACIÓN DE BASE DE DATOS Y TABLAS",
             "Crea la BBDD 'ecoruta_rds', define 3 tablas relacionales e inserta los datos del campus.")
        rds.crear_bd_y_tablas_rds()

        paso(10, "AMAZON RDS (MYSQL) - 3 CONSULTAS SQL EN FORMATO JSON",
              "Ejecuta 3 consultas analíticas con JOIN y muestra los resultados estructurados en JSON.")
        rds.ejecutar_tres_consultas_json()

        # BLOQUE 3: INTEGRACIÓN HÍBRIDA NOSQL + SQL
        paso(11, "INTEGRACIÓN DE DATOS - UNIÓN LÓGICA DYNAMODB + RDS EN UN JSON ÚNICO",
              "Filtra información de ambas bases de datos, las cruza por id_usuario y exporta el JSON final.")
        integracion.generar_json_unificado("integracion_ecoruta_aws.json")

        print("\n" + "=" * 88)
        print("EJECUCIÓN COMPLETADA AL 100% SIN ERRORES.")
        print("=" * 88)

    except Exception as exc:
        print(f"\n[ERROR CRÍTICO DURANTE LA EJECUCIÓN]: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
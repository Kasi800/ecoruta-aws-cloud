import json
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError
from config import AWS_REGION

dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
client = boto3.client("dynamodb", region_name=AWS_REGION)

TABLA_SIN_INDICE = "EcoRuta_Zonas"
TABLA_LSI = "EcoRuta_LecturasIoT"
TABLA_GSI = "EcoRuta_Rutas"


def _serializar(obj):
    if isinstance(obj, Decimal):
        return float(obj) if obj % 1 != 0 else int(obj)
    return str(obj)


def _imprimir_json(titulo, datos):
    print(f"  [RESULTADO - {titulo}]:")
    print(json.dumps(datos, indent=4, ensure_ascii=False, default=_serializar))


def limpiar_tablas_previas():
    """Elimina las tablas si ya existían para garantizar una ejecución limpia."""
    for nombre in [TABLA_SIN_INDICE, TABLA_LSI, TABLA_GSI]:
        try:
            tabla = dynamodb.Table(nombre)
            tabla.delete()
            tabla.wait_until_not_exists()
        except ClientError as e:
            if e.response["Error"]["Code"] != "ResourceNotFoundException":
                raise


def crear_tablas_dynamodb():
    """1. Crea 3 tablas: sin índices, con Índice Local (LSI) y con Índice Global (GSI)."""
    limpiar_tablas_previas()

    # A) Tabla 1: SIN índice local ni global
    t1 = dynamodb.create_table(
        TableName=TABLA_SIN_INDICE,
        KeySchema=[{"AttributeName": "id_zona", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "id_zona", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST"
    )

    # B) Tabla 2: CON Índice Local Secundario (LSI)
    t2 = dynamodb.create_table(
        TableName=TABLA_LSI,
        KeySchema=[
            {"AttributeName": "codigo_aula", "KeyType": "HASH"},
            {"AttributeName": "timestamp_lectura", "KeyType": "RANGE"}
        ],
        AttributeDefinitions=[
            {"AttributeName": "codigo_aula", "AttributeType": "S"},
            {"AttributeName": "timestamp_lectura", "AttributeType": "S"},
            {"AttributeName": "consumo_kwh", "AttributeType": "N"}
        ],
        LocalSecondaryIndexes=[
            {
                "IndexName": "LSI_Aula_Consumo",
                "KeySchema": [
                    {"AttributeName": "codigo_aula", "KeyType": "HASH"},
                    {"AttributeName": "consumo_kwh", "KeyType": "RANGE"}
                ],
                "Projection": {"ProjectionType": "ALL"}
            }
        ],
        BillingMode="PAY_PER_REQUEST"
    )

    # C) Tabla 3: CON Índice Global Secundario (GSI)
    t3 = dynamodb.create_table(
        TableName=TABLA_GSI,
        KeySchema=[{"AttributeName": "id_ruta", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "id_ruta", "AttributeType": "S"},
            {"AttributeName": "barrio_origen", "AttributeType": "S"},
            {"AttributeName": "co2_ahorrado_kg", "AttributeType": "N"}
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "GSI_Barrio_CO2",
                "KeySchema": [
                    {"AttributeName": "barrio_origen", "KeyType": "HASH"},
                    {"AttributeName": "co2_ahorrado_kg", "KeyType": "RANGE"}
                ],
                "Projection": {"ProjectionType": "ALL"}
            }
        ],
        BillingMode="PAY_PER_REQUEST"
    )

    for tabla in [t1, t2, t3]:
        tabla.wait_until_exists()

    print(f"  -> Tablas creadas y activas: '{TABLA_SIN_INDICE}' (sin índices), '{TABLA_LSI}' (LSI) y '{TABLA_GSI}' (GSI).")


def insertar_tres_registros_por_tabla():
    """2. Inserta 3 registros iniciales en cada una de las 3 tablas."""
    t_zonas = dynamodb.Table(TABLA_SIN_INDICE)
    zonas = [
        {"id_zona": "Z01", "barrio": "Nervion", "distancia_km": Decimal("4.2"), "carril_bici": True},
        {"id_zona": "Z02", "barrio": "Triana", "distancia_km": Decimal("6.5"), "carril_bici": True},
        {"id_zona": "Z03", "barrio": "Macarena", "distancia_km": Decimal("3.1"), "carril_bici": False},
        {"id_zona": "Z04", "barrio": "Los Remedios", "distancia_km": Decimal("5.8"), "carril_bici": True}
    ]
    for item in zonas[:3]:
        t_zonas.put_item(Item=item)

    t_iot = dynamodb.Table(TABLA_LSI)
    lecturas = [
        {"codigo_aula": "AULA-A1", "timestamp_lectura": "2026-05-10T08:30:00", "consumo_kwh": Decimal("12.4"), "ocupacion": 2},
        {"codigo_aula": "AULA-A1", "timestamp_lectura": "2026-05-10T10:30:00", "consumo_kwh": Decimal("4.1"), "ocupacion": 28},
        {"codigo_aula": "AULA-B2", "timestamp_lectura": "2026-05-10T09:00:00", "consumo_kwh": Decimal("9.8"), "ocupacion": 1}
    ]
    for item in lecturas:
        t_iot.put_item(Item=item)

    t_rutas = dynamodb.Table(TABLA_GSI)
    rutas = [
        {"id_ruta": "R101", "id_usuario": 1, "barrio_origen": "Nervion", "modo": "Bicicleta", "co2_ahorrado_kg": Decimal("2.4"), "estado": "Completada"},
        {"id_ruta": "R102", "id_usuario": 2, "barrio_origen": "Triana", "modo": "Carpooling", "co2_ahorrado_kg": Decimal("4.5"), "estado": "Completada"},
        {"id_ruta": "R103", "id_usuario": 3, "barrio_origen": "Nervion", "modo": "Autobus", "co2_ahorrado_kg": Decimal("1.2"), "estado": "Cancelada"}
    ]
    for item in rutas:
        t_rutas.put_item(Item=item)

    print("  -> Insertados 3 registros en cada una de las 3 tablas (9 registros totales).")


def crud_individual_por_tabla():
    """3, 4 y 5. Obtener, actualizar y eliminar un registro en cada tabla."""
    t_zonas = dynamodb.Table(TABLA_SIN_INDICE)
    t_iot = dynamodb.Table(TABLA_LSI)
    t_rutas = dynamodb.Table(TABLA_GSI)

    # --- OBTENER UN REGISTRO DE CADA TABLA ---
    r_zona = t_zonas.get_item(Key={"id_zona": "Z01"}).get("Item")
    r_iot = t_iot.get_item(Key={"codigo_aula": "AULA-A1", "timestamp_lectura": "2026-05-10T08:30:00"}).get("Item")
    r_ruta = t_rutas.get_item(Key={"id_ruta": "R101"}).get("Item")
    _imprimir_json("Obtener 1 registro por tabla", {"Zona": r_zona, "IoT": r_iot, "Ruta": r_ruta})

    # --- ACTUALIZAR UN REGISTRO DE CADA TABLA ---
    u_zona = t_zonas.update_item(
        Key={"id_zona": "Z01"},
        UpdateExpression="SET distancia_km = :d",
        ExpressionAttributeValues={":d": Decimal("4.5")},
        ReturnValues="ALL_NEW"
    )["Attributes"]

    u_iot = t_iot.update_item(
        Key={"codigo_aula": "AULA-A1", "timestamp_lectura": "2026-05-10T08:30:00"},
        UpdateExpression="SET consumo_kwh = :c",
        ExpressionAttributeValues={":c": Decimal("11.9")},
        ReturnValues="ALL_NEW"
    )["Attributes"]

    u_ruta = t_rutas.update_item(
        Key={"id_ruta": "R101"},
        UpdateExpression="SET co2_ahorrado_kg = :co2",
        ExpressionAttributeValues={":co2": Decimal("2.8")},
        ReturnValues="ALL_NEW"
    )["Attributes"]
    _imprimir_json("Actualizar 1 registro por tabla", {"Zona": u_zona, "IoT": u_iot, "Ruta": u_ruta})

    # --- ELIMINAR UN REGISTRO DE CADA TABLA (y reinsertar uno nuevo para mantener volumen de prueba) ---
    t_zonas.delete_item(Key={"id_zona": "Z03"})
    t_iot.delete_item(Key={"codigo_aula": "AULA-A1", "timestamp_lectura": "2026-05-10T10:30:00"})
    t_rutas.delete_item(Key={"id_ruta": "R103"})
    print("  -> Eliminado 1 registro específico en cada tabla (Z03, lectura AULA-A1 10:30 y ruta R103).")

    # Reinsertamos registros frescos para que las consultas posteriores tengan datos ricos
    t_zonas.put_item(Item={"id_zona": "Z04", "barrio": "Los Remedios", "distancia_km": Decimal("5.8"), "carril_bici": True})
    t_zonas.put_item(Item={"id_zona": "Z05", "barrio": "Santa Justa", "distancia_km": Decimal("2.3"), "carril_bici": False})
    t_iot.put_item(Item={"codigo_aula": "AULA-C3", "timestamp_lectura": "2026-05-10T11:00:00", "consumo_kwh": Decimal("14.2"), "ocupacion": 0})
    t_iot.put_item(Item={"codigo_aula": "AULA-A1", "timestamp_lectura": "2026-05-10T12:00:00", "consumo_kwh": Decimal("3.5"), "ocupacion": 25})
    t_rutas.put_item(Item={"id_ruta": "R104", "id_usuario": 4, "barrio_origen": "Nervion", "modo": "Bicicleta", "co2_ahorrado_kg": Decimal("3.1"), "estado": "Completada"})
    t_rutas.put_item(Item={"id_ruta": "R105", "id_usuario": 5, "barrio_origen": "Triana", "modo": "Carpooling", "co2_ahorrado_kg": Decimal("5.2"), "estado": "Completada"})
    t_rutas.put_item(Item={"id_ruta": "R106", "id_usuario": 1, "barrio_origen": "Nervion", "modo": "Patinete", "co2_ahorrado_kg": Decimal("0.9"), "estado": "Cancelada"})


def obtener_todos_los_registros():
    """6. Obtiene y muestra todos los registros de cada tabla mediante Scan."""
    todos = {
        TABLA_SIN_INDICE: dynamodb.Table(TABLA_SIN_INDICE).scan().get("Items", []),
        TABLA_LSI: dynamodb.Table(TABLA_LSI).scan().get("Items", []),
        TABLA_GSI: dynamodb.Table(TABLA_GSI).scan().get("Items", [])
    }
    _imprimir_json("Todos los registros actuales en las 3 tablas", todos)


def filtrado_scan_y_gsi():
    """7. Filtrado con Scan en tablas 1 y 2, y consulta usando el Índice Global (GSI) en tabla 3."""
    res_zonas = dynamodb.Table(TABLA_SIN_INDICE).scan(
        FilterExpression=Attr("carril_bici").eq(True)
    ).get("Items", [])

    res_iot = dynamodb.Table(TABLA_LSI).scan(
        FilterExpression=Attr("consumo_kwh").gt(Decimal("8.0"))
    ).get("Items", [])

    # Uso explícito del Índice Global Secundario 'GSI_Barrio_CO2'
    res_rutas_gsi = dynamodb.Table(TABLA_GSI).query(
        IndexName="GSI_Barrio_CO2",
        KeyConditionExpression=Key("barrio_origen").eq("Nervion") & Key("co2_ahorrado_kg").gte(Decimal("2.0"))
    ).get("Items", [])

    _imprimir_json("Filtrado Scan (Zonas/IoT) + Query con Índice Global (Rutas)", {
        "Zonas_con_carril_bici (Scan)": res_zonas,
        "IoT_alto_consumo (Scan)": res_iot,
        "Rutas_Nervion_CO2>=2 (GSI_Barrio_CO2)": res_rutas_gsi
    })


def eliminacion_condicional_con_gsi():
    """8. Eliminación condicional en cada tabla, utilizando el Índice Global en la tabla 3."""
    # Tabla 1: Eliminar zona Z05 solo si NO tiene carril bici
    dynamodb.Table(TABLA_SIN_INDICE).delete_item(
        Key={"id_zona": "Z05"},
        ConditionExpression=Attr("carril_bici").eq(False)
    )

    # Tabla 2: Eliminar lectura de AULA-B2 solo si la ocupación es menor a 3 personas
    dynamodb.Table(TABLA_LSI).delete_item(
        Key={"codigo_aula": "AULA-B2", "timestamp_lectura": "2026-05-10T09:00:00"},
        ConditionExpression=Attr("ocupacion").lt(3)
    )

    # Tabla 3: Localizamos mediante el Índice Global 'GSI_Barrio_CO2' las rutas de Nervion con ahorro < 1.0 kg
    candidatas_gsi = dynamodb.Table(TABLA_GSI).query(
        IndexName="GSI_Barrio_CO2",
        KeyConditionExpression=Key("barrio_origen").eq("Nervion") & Key("co2_ahorrado_kg").lt(Decimal("1.0"))
    ).get("Items", [])

    eliminadas_gsi = []
    for item in candidatas_gsi:
        dynamodb.Table(TABLA_GSI).delete_item(
            Key={"id_ruta": item["id_ruta"]},
            ConditionExpression=Attr("estado").eq("Cancelada")
        )
        eliminadas_gsi.append(item["id_ruta"])

    print(f"  -> Eliminación condicional completada: Z05 (sin carril bici), AULA-B2 (ocupación < 3) y rutas vía GSI {eliminadas_gsi}.")


def consultas_multiples_filtros():
    """9. Consulta aplicando múltiples condiciones combinadas (AND) en cada tabla."""
    f_zonas = dynamodb.Table(TABLA_SIN_INDICE).scan(
        FilterExpression=Attr("carril_bici").eq(True) & Attr("distancia_km").gt(Decimal("4.3"))
    ).get("Items", [])

    f_iot = dynamodb.Table(TABLA_LSI).scan(
        FilterExpression=Attr("consumo_kwh").gt(Decimal("10.0")) & Attr("ocupacion").lte(2)
    ).get("Items", [])

    f_rutas = dynamodb.Table(TABLA_GSI).scan(
        FilterExpression=Attr("estado").eq("Completada") & Attr("co2_ahorrado_kg").gte(Decimal("3.0"))
    ).get("Items", [])

    _imprimir_json("Consultas con Múltiples Filtros Combinados", {
        "Zonas (carril_bici=True AND distancia>4.3)": f_zonas,
        "IoT (consumo>10 AND ocupacion<=2)": f_iot,
        "Rutas (estado=Completada AND co2>=3.0)": f_rutas
    })


def ejecutar_partiql_en_tres_tablas():
    """10. Ejecuta sentencias PartiQL (SELECT) en cada una de las 3 tablas."""
    stmt_1 = f"SELECT id_zona, barrio, distancia_km FROM \"{TABLA_SIN_INDICE}\" WHERE distancia_km > 4"
    stmt_2 = f"SELECT codigo_aula, consumo_kwh, ocupacion FROM \"{TABLA_LSI}\" WHERE ocupacion = 0"
    stmt_3 = f"SELECT id_ruta, id_usuario, barrio_origen, modo, co2_ahorrado_kg FROM \"{TABLA_GSI}\" WHERE estado = 'Completada'"

    res_1 = client.execute_statement(Statement=stmt_1).get("Items", [])
    res_2 = client.execute_statement(Statement=stmt_2).get("Items", [])
    res_3 = client.execute_statement(Statement=stmt_3).get("Items", [])

    _imprimir_json("Resultados de Sentencias PartiQL en las 3 tablas", {
        "PartiQL_Zonas": res_1,
        "PartiQL_IoT": res_2,
        "PartiQL_Rutas": res_3
    })
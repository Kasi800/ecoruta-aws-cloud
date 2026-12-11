import json
from datetime import datetime, timezone
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Attr
import mysql.connector
from config import AWS_REGION, RDS_CONFIG


def _serializar(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    return str(obj)


def generar_json_unificado(nombre_archivo="integracion_ecoruta_aws.json"):
    # 1. Obtener datos filtrados de DynamoDB (Rutas completadas con ahorro >= 2.0 kg CO2)
    dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    tabla_rutas = dynamodb.Table("EcoRuta_Rutas")
    rutas_filtradas = tabla_rutas.scan(
        FilterExpression=Attr("estado").eq("Completada") & Attr("co2_ahorrado_kg").gte(Decimal("2.0"))
    ).get("Items", [])

    # También obtenemos alertas IoT críticas de DynamoDB
    tabla_iot = dynamodb.Table("EcoRuta_LecturasIoT")
    alertas_iot = tabla_iot.scan(
        FilterExpression=Attr("consumo_kwh").gt(Decimal("10.0"))
    ).get("Items", [])

    # 2. Obtener datos filtrados de RDS MySQL (Usuarios activos con >= 400 ecopuntos)
    conn = mysql.connector.connect(**RDS_CONFIG)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT u.id_usuario, u.nombre_completo, u.rol, u.email, u.ecopuntos_saldo,
               d.nombre_departamento, d.edificio
        FROM usuarios_campus u
        INNER JOIN departamentos_campus d ON u.id_departamento = d.id_departamento
        WHERE u.activo = TRUE AND u.ecopuntos_saldo >= 400;
    """)
    usuarios_rds = {row["id_usuario"]: row for row in cursor.fetchall()}
    cursor.close()
    conn.close()

    # 3. Unión lógica (JOIN en memoria por id_usuario) entre RDS y DynamoDB
    perfiles_integrados = []
    for uid, info_rds in usuarios_rds.items():
        rutas_usuario = [
            {
                "id_ruta": r["id_ruta"],
                "barrio_origen": r["barrio_origen"],
                "modo_transporte": r["modo"],
                "co2_ahorrado_kg": float(r["co2_ahorrado_kg"])
            }
            for r in rutas_filtradas if int(r["id_usuario"]) == uid
        ]

        perfiles_integrados.append({
            "id_usuario": uid,
            "datos_academicos_rds": {
                "nombre": info_rds["nombre_completo"],
                "rol": info_rds["rol"],
                "email": info_rds["email"],
                "departamento": info_rds["nombre_departamento"],
                "edificio": info_rds["edificio"],
                "ecopuntos_saldo": info_rds["ecopuntos_saldo"]
            },
            "actividad_movilidad_dynamodb": {
                "total_rutas_sostenibles_filtradas": len(rutas_usuario),
                "co2_total_ahorrado_kg": round(sum(x["co2_ahorrado_kg"] for x in rutas_usuario), 2),
                "detalle_rutas": rutas_usuario
            }
        })

    documento_final = {
        "proyecto": "EcoRuta Campus - Informe Integrado AWS (DynamoDB + RDS)",
        "fecha_generacion_utc": datetime.now(timezone.utc).isoformat(),
        "criterios_filtrado_aplicados": {
            "dynamodb_rutas": "estado == 'Completada' AND co2_ahorrado_kg >= 2.0",
            "dynamodb_iot": "consumo_kwh > 10.0",
            "rds_mysql_usuarios": "activo == TRUE AND ecopuntos_saldo >= 400"
        },
        "resumen_ejecutivo": {
            "usuarios_destacados_integrados": len(perfiles_integrados),
            "rutas_sostenibles_analizadas": len(rutas_filtradas),
            "alertas_energeticas_detectadas": len(alertas_iot)
        },
        "usuarios_y_movilidad_integrada": perfiles_integrados,
        "alertas_energeticas_aulas_dynamodb": alertas_iot
    }

    with open(nombre_archivo, "w", encoding="utf-8") as f:
        json.dump(documento_final, f, indent=4, ensure_ascii=False, default=_serializar)

    print(f"  -> Archivo JSON unificado generado correctamente: '{nombre_archivo}'")
    print(json.dumps(documento_final, indent=4, ensure_ascii=False, default=_serializar))
    return documento_final
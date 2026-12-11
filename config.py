import os
from dotenv import load_dotenv
load_dotenv()

# Configuración de AWS (usa variables de entorno)
AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

# Configuración de Amazon RDS (MySQL)
RDS_CONFIG = {
    "host": os.getenv("RDS_HOST", "tu-instancia-rds.xxxxxxxxxxxx.us-east-1.rds.amazonaws.com"),
    "port": int(os.getenv("RDS_PORT", 3306)),
    "user": os.getenv("RDS_USER", "admin"),
    "password": os.getenv("RDS_PASSWORD", "TuPasswordSegura123!"),
    "database": os.getenv("RDS_DB_NAME", "ecoruta_rds")
}
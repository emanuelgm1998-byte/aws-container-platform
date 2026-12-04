# Guía operativa

Verifica el SHA-256 y extrae el paquete en un directorio nuevo. Ejecuta `scripts/install.ps1` en PowerShell o `bash scripts/install.sh` en Linux. Utiliza el intérprete del entorno virtual para ejecutar `configure --profile starter`, `preflight` y `validate`. Usa `validate --full` con Terraform disponible para las pruebas simuladas.

El archivo YAML controla servicios, rutas, escalamiento y recursos opcionales. Usa un digest inmutable para una imagen existente y referencias ARN para secretos. Las tareas permanecen sin IP pública. Los endpoints de AWS requieren DNS privado y no proporcionan salida genérica a Internet. Para registros externos, verifica la salida y la autenticación.

El despliegue futuro requiere autorización del dueño de la cuenta, credenciales temporales y revisión del hash exacto del plan. El orden es Bootstrap, Foundation, Data cuando corresponda y Runtime. Una reversión de aplicación prepara un nuevo plan para un digest previamente saludable. Las restauraciones de datos y de estado se revisan por separado.

[Configuración](CONFIGURATION.md) · [Despliegue autorizado](DEPLOYMENT.md) · [Costos](../COST-ESTIMATION.md) · [Validación](../VALIDATION.md)

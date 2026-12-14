![AWS Container Platform con el grifo dorado](assets/banner.es.png)

# AWS Container Platform

**Dimensiona servicios privados en ECS Fargate antes de aprobar el despliegue.**

Candidato de ingeniería 1.0.0 · Arquitectura V3 · Serie 03/07 · [English](README.md)

Plataforma Amazon ECS Fargate para APIs, aplicaciones web y workers, operada en la cuenta AWS del comprador. Una configuración YAML define red privada, revisiones de contenedor, rutas y escalamiento. Cuatro stacks Terraform separan infraestructura compartida, datos persistentes y servicios.

**Estado de entrega:** infraestructura y herramientas locales implementadas. Permanecen seis hallazgos de Checkov y la aceptación de un despliegue real. [Validación y límites](VALIDATION.md)

[Arquitectura](#arquitectura) · [Inicio rápido](#inicio-rápido) · [Validación](#seguridad-y-validación) · [Consultas comerciales](#entrega-y-consultas-comerciales)

## Valor para el negocio

Para equipos SaaS, responsables de aplicaciones y consultores que necesitan un entorno ECS repetible para sus propios contenedores.

| Necesidad | Mecanismo incluido | Utilidad para el equipo |
| --- | --- | --- |
| Un entorno común para varias aplicaciones | Contrato de configuración con servicios independientes | Revisar rutas, capacidad y versiones de forma consistente. |
| Controlar los cambios de aplicación | Digest inmutable, actualización gradual y circuit breaker | Hacer explícita la revisión prevista para entrega y recuperación. |
| Integrarse con infraestructura existente | Referencias a red, registro y datos externos | Definir qué crea la plataforma y qué conserva el cliente. |

El equipo aporta su imagen. Capacidad, disponibilidad, seguridad y operación se aceptan para cada entorno del comprador.

### ¿Cuánta capacidad reserva esta configuración?

La API de ejemplo reserva una tarea, 256 unidades de CPU y 512 MiB. El informe separa capacidad mínima, deseada y máxima por servicio y en total. Excluye la capacidad temporal durante el despliegue, el consumo observado y los precios.

**Prueba local** · Python 3.10–3.14 con [requirements.txt](requirements.txt) · [Código](container_platform/capacity.py) · [Pruebas](tests/test_capacity.py)

```sh
python -m container_platform capacity --config config/platform.example.yaml
```

## Arquitectura

![Arquitectura AWS con Fargate privado, entrega controlada y datos opcionales](architecture/diagrams/high-level.png)

Bootstrap, Foundation, Data y Runtime tienen estados independientes. Las tareas ECS usan subredes privadas; RDS y EFS opcionales usan subredes de datos aisladas. Route 53 resuelve el nombre opcional, ACM aporta el certificado del ALB y WAF es una asociación regional opcional. GitHub Actions pertenece al plano de entrega.

[12 diagramas editables](architecture/diagrams/README.md) · [Decisiones](ARCHITECTURE-DECISIONS.md) · [Modelo de amenazas](architecture/threat-model/README.md)

## Capacidades y perfiles

- VPC gestionada o red existente; endpoints, NAT por zona o salida aportada por el cliente.
- Registros gestionados o externos, imágenes por digest y configuración Linux X86_64/ARM64.
- ALB interno o público, HTTPS, reglas por host/ruta y asociaciones DNS/WAF opcionales.
- RDS PostgreSQL y EFS opcionales, cifrado, estado separado e integración AWS Backup.
- Roles de tarea y ejecución separados, telemetría CloudWatch y escalamiento por servicio.

| Perfil | Configuración inicial | Uso previsto |
| --- | --- | --- |
| Starter | Un servicio y una tarea, rutas opcionales | Primera aplicación. |
| Professional | Varios servicios, escalamiento y datos/HTTPS opcionales | Equipos SaaS con aplicaciones independientes. |
| Enterprise | Núcleo compartido, mayor retención y estados por entorno | Varios entornos con gobierno definido. |

Todos comienzan en Development Mode. Los servicios con costo se eligen explícitamente. Los modos de integración cubren uso independiente, infraestructura del cliente, salidas de AWS Secure Cloud Foundation y digests de AWS DevSecOps Platform.

[Configuración y propiedad](docs/CONFIGURATION.md) · [Costos](COST-ESTIMATION.md) · [Versiones](versions.lock)

## Inicio rápido

Usa Python 3.10–3.14 desde la raíz del proyecto. El instalador mantiene el entorno virtual dentro del workspace.

**PowerShell**

```powershell
.\scripts\install.ps1
.\.venv\Scripts\python.exe -m container_platform configure --profile starter
.\.venv\Scripts\python.exe -m container_platform validate
```

**Bash**

```bash
bash scripts/install.sh
.venv/bin/python -m container_platform configure --profile starter
.venv/bin/python -m container_platform validate
```

[Inicio rápido completo](QUICKSTART.md) · [Guía operativa en español](docs/GUIA-OPERATIVA.es.md) · [Tu propio contenedor](docs/CONFIGURATION.md#bring-your-own-container) · [Despliegue](docs/DEPLOYMENT.md)

## Seguridad y validación

Development Mode bloquea operaciones AWS antes de usar credenciales o subprocesos. Terraform local usa backend desactivado y proveedores simulados. La entrega futura comprueba cuenta, región, entorno, fuente y digest del plan.

Pasaron **11 pruebas Python/HTTP** y **seis pruebas Terraform simuladas**, junto con Ruff, TFLint, Gitleaks y actionlint. Checkov registró **164 comprobaciones aprobadas, seis fallidas y ninguna omitida**; su control estricto sigue activo. Docker Engine, Linux nativo, workflows alojados y despliegue AWS permanecen sin verificar.

La capacidad fija pertenece a Terraform. Cuando hay escalamiento, el objetivo de escalamiento controla el número deseado y Terraform controla sus límites. Recuperar una imagen requiere un nuevo plan aprobado.

[Evidencia y hallazgos](VALIDATION.md) · [Seguridad](SECURITY.md) · [Operación](docs/OPERATIONS.md) · [AWS Well-Architected](docs/WELL-ARCHITECTED.md)

## Mapa del repositorio

| Ruta | Contenido |
| --- | --- |
| [container_platform](container_platform/) | CLI, configuración, entregas y empaquetado |
| [terraform](terraform/) | Cuatro stacks y módulos compartidos |
| [workflows](.github/workflows/) | CI, empaquetado y plan/aplicación protegidos |
| [examples](examples/) | Aplicación HTTP y configuraciones |
| [tests](tests/) | Comportamiento local e integridad |

## Entrega y consultas comerciales

[Ficha comercial y piloto propuesto](COMMERCIAL-BRIEF.es.md) · [Comparar las soluciones AWS](https://github.com/emanuelgm1998-byte/emanuelgm1998-byte/blob/main/SOLUTIONS.es.md)

El candidato v1.0.0 reúne código, diagramas y documentación para una evaluación técnica y una implementación con alcance acordado.

| Incluido | Por acordar y validar para producción |
| --- | --- |
| CLI, perfiles y ejemplos | Compatibilidad, procedencia de imagen e incorporación |
| Cuatro stacks y workflows | Red, IAM, capacidad y despliegue real |
| Rutas, datos, escalamiento y monitoreo opcionales | Costos, hallazgos de seguridad y recuperación |
| Diagramas, pruebas, guías y empaquetado con checksums | Licencia, traspaso operativo y soporte |

**Ruta de evaluación:** validar un perfil → mapear contenedores y recursos existentes → revisar seguridad y costos → acordar pruebas de despliegue y recuperación.

[Descargar candidato v1.0.0](https://github.com/emanuelgm1998-byte/aws-container-platform/releases/tag/v1.0.0) · [Alcance comercial](PRODUCT.md) · [Informe de ingeniería](FINAL-ENGINEERING-REPORT.md) · [Licencia](LICENSE)

El ZIP determinista incluye fuentes, Terraform, documentación, pruebas, diagramas, manifiesto SHA-256 e inventario SPDX cuando se aporta. Cada release conserva su versión fija. Los términos de uso comercial y redistribución requieren acuerdo con el propietario.

Para definir el piloto, [contacta a Emanuel Gonzalez Michea](https://www.linkedin.com/in/emanuel-gonzalez-michea/) con el digest de imagen, el endpoint de salud, el tráfico esperado, las necesidades de persistencia y las referencias de red existentes. Licencia, implementación, precio y soporte se acuerdan por separado; el repositorio no incluye un servicio gestionado ni un SLA.

## Autor y credenciales

**Emanuel Gonzalez Michea** · [GitHub](https://github.com/emanuelgm1998-byte) · [LinkedIn](https://www.linkedin.com/in/emanuel-gonzalez-michea/)

Selecciona una insignia para verificar la credencial en Credly.

<a href="https://www.credly.com/badges/c7b45e88-75bf-41cf-9637-da95e00c4543"><img src="assets/aws-developer.png" width="126" height="126" alt="AWS Certified Developer – Associate"></a>
<a href="https://www.credly.com/badges/896d0fff-96f8-4eb8-8428-bc3d9430b7ce"><img src="assets/security-plus.png" width="126" height="126" alt="CompTIA Security+ ce Certification"></a>

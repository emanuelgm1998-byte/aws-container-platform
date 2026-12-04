![AWS Container Platform 03/07 con el grifo dorado](assets/banner.es.png)

# AWS Container Platform

**Build. Deploy. Scale. Secure.**

Versión 1.0.0 · Arquitectura V3 · [English](README.md)

Plataforma reutilizable para aplicaciones, APIs y workers en Amazon ECS Fargate, operada en la cuenta AWS del comprador. La configuración YAML controla red privada, imágenes inmutables, rutas y escalamiento.

## Valor para el equipo

La plataforma aplica el mismo contrato a una aplicación inicial o a varios servicios independientes. El comprador aporta sus contenedores y conserva el control del entorno, los datos y los costos.

## Arquitectura

![Fargate privado, entrega controlada y datos opcionales en AWS](architecture/diagrams/high-level.png)

Terraform separa el estado y ciclo de vida de Bootstrap, Foundation, Data y Runtime. Route 53 resuelve DNS, ACM aporta el certificado del ALB y WAF es una asociación opcional. Las tareas se ejecutan sin IP pública. [Diagramas editables](architecture/diagrams/README.md)

## Capacidades y perfiles

| Perfil | Alcance |
| --- | --- |
| Starter | Un servicio y una tarea por defecto. |
| Professional | Servicios múltiples, escalamiento por servicio y opciones HTTPS y de datos. |
| Enterprise | Mismo núcleo, estado por entorno y controles de aprobación adicionales. |

Puedes usar la red gestionada, aportar una red existente, integrar AWS Secure Cloud Foundation o consumir un digest de AWS DevSecOps Platform. [Configuración y propiedad](docs/CONFIGURATION.md)

## Inicio rápido

**Windows PowerShell**

```powershell
.\scripts\install.ps1
.\.venv\Scripts\python.exe -m container_platform configure --profile starter
.\.venv\Scripts\python.exe -m container_platform validate
```

**Linux Bash**

```bash
bash scripts/install.sh
.venv/bin/python -m container_platform configure --profile starter
.venv/bin/python -m container_platform validate
```

[Guía operativa en español](docs/GUIA-OPERATIVA.es.md) · [Inicio rápido completo](QUICKSTART.md)

## Seguridad, validación y distribución

El modo Development bloquea las llamadas AWS. Consulta la [evidencia local](VALIDATION.md), las [estimaciones de costos](COST-ESTIMATION.md) y el [informe de ingeniería](FINAL-ENGINEERING-REPORT.md) para los resultados y límites comprobados. La licencia comercial definitiva queda pendiente del propietario. [Alcance del producto](PRODUCT.md)

## Autor y credenciales

**Emanuel Gonzalez Michea** · [GitHub](https://github.com/emanuelgm1998-byte) · [LinkedIn](https://www.linkedin.com/in/emanuel-gonzalez-michea/)

Selecciona un sello para verificar la credencial en Credly.

<a href="https://www.credly.com/badges/c7b45e88-75bf-41cf-9637-da95e00c4543"><img src="assets/aws-developer.png" width="126" height="126" alt="AWS Certified Developer – Associate"></a>
<a href="https://www.credly.com/badges/896d0fff-96f8-4eb8-8428-bc3d9430b7ce"><img src="assets/security-plus.png" width="126" height="126" alt="CompTIA Security+ ce Certification"></a>

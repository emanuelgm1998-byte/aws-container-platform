# AWS Container Platform — ficha comercial

[English](COMMERCIAL-BRIEF.md) · [Documentación técnica](README.es.md) · [Comparar soluciones](https://github.com/emanuelgm1998-byte/emanuelgm1998-byte/blob/main/SOLUTIONS.es.md)

## Decisión de negocio

**Incorporar un contenedor existente a una base consistente de ejecución privada en ECS Fargate.**

Equipos SaaS y de aplicaciones con una API, servicio web o worker en contenedor y un responsable de infraestructura definido.

## Piloto propuesto

Seleccionar un digest de imagen y un servicio. Acordar salud, entrada, salida y persistencia; después validar un perfil antes de planificar un despliegue autorizado.

El comprador aporta el digest de imagen, el endpoint de salud, el tráfico esperado, las necesidades de persistencia y las referencias de red existentes. El alcance y los entregables se acuerdan antes de intervenir su entorno.

| Entregable del piloto | Contenido que debe acordarse |
| --- | --- |
| Incorporación de servicio | Imagen, puertos, salud, rutas y recursos revisados |
| Límite de infraestructura | Propiedad entre los stacks de bootstrap, foundation, datos y runtime |
| Aceptación operativa | Evidencia de despliegue, escalado, rollback y recuperación de datos seleccionada |

## Evidencia disponible y aceptación pendiente

El candidato incluye cuatro stacks Terraform, CLI de configuración, workflows de entrega y documentación operativa. El registro aprobó 11 pruebas Python/HTTP y seis pruebas Terraform simuladas. Se mantienen seis hallazgos Checkov; están pendientes la ejecución con Docker Engine y la aceptación AWS real. [Consultar el registro técnico](README.es.md#seguridad-y-validación).

**Criterios propuestos para el entorno del comprador:** La imagen aportada inicia y supera los controles de salud; funcionan rutas y conectividad privada; se mide el escalado; un rollback aprobado restaura la imagen seleccionada; la persistencia cumple los objetivos de recuperación acordados.

## Límites del alcance

El comprador aporta la imagen de aplicación. Dimensionamiento, dependencias externas, migración de datos y disponibilidad dependen de esa aplicación. El candidato no establece aceptación productiva para cualquier imagen.

El comprador conserva el control de cuentas, datos, credenciales y autorizaciones. Deben acordarse responsables, costos AWS y de terceros, recuperación y tratamiento de defectos. La licencia vigente del repositorio determina los derechos actuales; servicios profesionales, hosting y soporte requieren términos separados. Este documento no fija precios, SLA ni garantiza ahorros o cumplimiento.

## Siguiente paso

[Conversar sobre el piloto](https://www.linkedin.com/in/emanuel-gonzalez-michea/) con el digest de imagen, el endpoint de salud, el tráfico esperado, las necesidades de persistencia y las referencias de red existentes. La primera decisión es concretar un escenario y su evidencia de aceptación.

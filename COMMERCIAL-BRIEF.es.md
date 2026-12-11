# Container Platform — ficha comercial

[English](COMMERCIAL-BRIEF.md) · [Documentación técnica](README.es.md)

## Decisión que facilita

Dar a los equipos una base consistente de ejecución privada en ECS Fargate.

Cliente objetivo: Equipos SaaS con APIs y servicios empaquetados en contenedores. El propósito de la evaluación es comprobar encaje técnico antes de acordar implementación, licencia o soporte.

## Alcance disponible

Cuatro stacks Terraform, configuración por servicio y referencias inmutables de entrega.

**Madurez:** Candidato de ingeniería; seis hallazgos de política registrados y aceptación real pendientes. El README y los informes de validación identifican las pruebas ejecutadas y sus límites. La disponibilidad pública del código no modifica su licencia.

## Ejemplo de evaluación

El comprador aporta: digest del contenedor, comprobaciones de salud, tráfico, persistencia y requisitos de red. Se selecciona un escenario acotado y se ejecuta la validación local documentada. Los resultados se convierten en una lista de decisiones, dependencias y trabajo pendiente para ese entorno.

## Modalidades para acordar

| Modalidad | Resultado que debe especificarse en la propuesta |
| --- | --- |
| Revisión de arquitectura | Alcance, restricciones, decisiones técnicas y backlog priorizado |
| Piloto acotado | Un escenario, datos autorizados y evidencia de aceptación |
| Implementación e integración | Adaptación al entorno, pruebas y plan de recuperación |
| Transferencia operativa | Runbooks, responsables, formación y condiciones de soporte |

Estas modalidades sirven para definir una propuesta; no constituyen paquetes contratados, precios publicados ni promesas de disponibilidad.

## Criterios de aceptación propuestos

Imagen iniciada correctamente; rutas y salud verificadas; escalado, rollback y recuperación cumplen objetivos acordados.

Cada contrato debe concretar alcance, entorno, responsables, evidencia requerida y tratamiento de defectos. Los resultados locales no sustituyen las pruebas en la infraestructura del comprador.

## Responsabilidades y costos

El comprador controla sus cuentas, datos, credenciales y autorizaciones. La propuesta debe identificar los recursos creados, los existentes, el propietario del estado y los costos de servicios externos. No se garantizan ahorros, cumplimiento normativo, disponibilidad ni SLA con este repositorio.

Licencia, servicios profesionales, hosting y soporte se acuerdan por separado. Revisar las condiciones del repositorio antes del uso o la redistribución comercial.

## Próximo paso

[Contactar a Emanuel Gonzalez Michea](https://www.linkedin.com/in/emanuel-gonzalez-michea/) con el problema de negocio, entorno actual, escenario prioritario y criterios de éxito. No enviar secretos ni información de clientes por canales públicos.

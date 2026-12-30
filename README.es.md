<p align="center"><img src="custom_components/tuya_lock/brand/icon.png" width="128" alt=""></p>

<h1 align="center">Tuya Lock para Home Assistant</h1>

<p align="center">Batería, aperturas y alarmas de tu cerradura Tuya con video, con la conexión de Tuya que ya tienes.</p>

[English](README.md)

> [!WARNING]
> **Versión inicial.** En una cerradura real confirmamos la apertura con huella y desde el teléfono, el seguro, el timbre y la cámara. Faltan por confirmar los otros métodos de apertura, las alarmas y la entidad Cerradura. No la uses como tu única alerta de seguridad.

## Por qué existe

La app de Tuya muestra la batería de la cerradura, quién abrió la puerta y sus alarmas. En Home Assistant, la misma cerradura aparecía con el mensaje *"Este dispositivo no tiene entidades"*.

Los datos ya estaban ahí. La integración oficial de Tuya descarga la cerradura con su batería y sus eventos, pero:

1. No crea entidades para la categoría `videolock`.
2. Solo pide a Tuya avisos en vivo de los dispositivos que tienen entidades, así que las aperturas nunca llegaban a Home Assistant.

Esta integración cubre esos dos vacíos, y nada más:

**Cerradura → nube de Tuya → integración oficial de Tuya → Tuya Lock → batería, aperturas, alarmas y timbre**

No necesitas cuenta de desarrollador, claves ni otro inicio de sesión, salvo para la apertura remota, que es opcional.

La meta es que esto **deje de ser necesario**: cuando esté probado en cerraduras reales, queremos proponer el soporte a la integración oficial.

## Qué obtienes

Las entidades aparecen en la página que tu cerradura ya tiene. Solo ves las que informa tu modelo.

| Entidad | Qué te dice |
|---|---|
| **Batería** | Porcentaje restante |
| **Desbloqueo** (evento) | Cómo se abrió: huella, contraseña, tarjeta, rostro, palma, ojo, contraseña temporal o dinámica, llave, teléfono, voz o desde dentro. `user_id` trae el número del usuario en la cerradura |
| **Alarma** (evento) | Huella, contraseña, tarjeta o rostro incorrectos, problemas del pestillo, puerta sin cerrar, llave insertada, temperatura alta, batería baja o coacción |
| **Timbre** (evento) | Alguien tocó |
| **Seguro** | Con seguro o sin seguro, según informa la cerradura |
| **Puerta** | Abierta o cerrada. Solo si eliges un sensor de puerta, ver abajo |
| **Cerradura** | Estado, última apertura y apertura con PIN. Solo si configuras la apertura remota, y **deshabilitada** al inicio |
| **Cámara** | Video en vivo. **Deshabilitada** al inicio |

### Qué no hace

- **No bloquea la puerta.** En la cerradura que probamos, la orden de Tuya para bloquearla la *abrió*, así que esta integración nunca la envía.
- No abre la puerta, salvo que configures la apertura remota.
- La cerradura no sabe si la puerta está físicamente abierta. Para eso necesitas un sensor en la puerta.
- No lee ni cambia contraseñas, huellas ni tarjetas.
- No tiene los ajustes de la app, como volumen o idioma: Tuya no los envía por esta conexión.
- Muestra el número de usuario, no el nombre que le pusiste en la app.

## Requisitos

- Home Assistant 2026.12.4 o posterior.
- La [integración oficial de Tuya](https://www.home-assistant.io/integrations/tuya/) funcionando, con tu cerradura en ella.
- Una cerradura de la categoría `videolock`. Para saberlo, abre la cerradura en Home Assistant, elige **Descargar diagnósticos** y busca `"category"`.

## Instalación

1. En HACS, abre el menú ⋮ → **Repositorios personalizados**, agrega `https://github.com/felipegodoycc/ha-tuya-lock` como **Integración** y descarga **Tuya Lock**.
2. Reinicia Home Assistant.
3. Ve a **Ajustes → Dispositivos y servicios → Añadir integración** y elige **Tuya Lock**. No hay nada que llenar.
4. Abre tu cerradura desde la integración **Tuya**. Ahí están las entidades.

Sin HACS: copia `custom_components/tuya_lock` a la carpeta `custom_components` de tu configuración y sigue desde el paso 2.

## Agregar un sensor de puerta

Si tienes un sensor de apertura en la puerta, de cualquier marca, puede ser parte de la cerradura:

1. Ve a **Ajustes → Dispositivos y servicios → Tuya Lock → Configurar → Sensor de puerta**.
2. Elige el sensor.

**Puerta** aparece en la cerradura y sigue a ese sensor. Si el sensor falla, Puerta se muestra como no disponible en vez de cerrada. Si cambias el nombre de la entidad del sensor, elígelo de nuevo. Funciona con una cerradura.

## Apertura remota (opcional)

> [!CAUTION]
> Las claves de esta sección pueden abrir tu casa. Quedan en la configuración de Home Assistant y en sus copias de seguridad, sin cifrado propio de esta integración.

1. En [iot.tuya.com](https://iot.tuya.com), crea un proyecto en el centro de datos de tu cuenta, vincula tu cuenta de la app y activa **Smart Lock Open Service**. La prueba hay que renovarla cada cierto tiempo.
2. Ve a **Tuya Lock → Configurar → Apertura remota**, escribe el Access ID, el Access Secret y un PIN nuevo de 6 a 8 dígitos. Le pregunta a Tuya si tu cerradura se puede abrir, sin abrirla.
3. En la página de la cerradura, habilita la entidad **Cerradura**.

- Cada apertura necesita el PIN. Después de 5 incorrectos espera 5 minutos.
- Si pones un **código predeterminado** en las opciones de la entidad, Home Assistant completa el PIN para todos. No lo uses si quieres que el PIN te proteja.
- Si una automatización tiene el PIN, quien pueda verla puede ver el PIN. Home Assistant también lo incluye en su evento interno de la acción.
- No compartas la entidad con asistentes de voz ni de IA.
- Nunca intenta dos veces. Si no puede confirmar la apertura, revisa la puerta.
- Para desactivarla, guarda los tres campos vacíos y elimina el proyecto en Tuya.

## Cámara

Pide el video con la conexión de la integración oficial, así que no necesita claves. Funciona en la cerradura que probamos, pero Tuya puede rechazarla en otros modelos.

1. En la página de la cerradura, habilita la entidad **Cámara**.
2. Ábrela para ver el video en vivo. La cerradura puede tardar unos segundos en despertar.
3. Si la imagen sale girada, abre la configuración de la entidad (el engranaje) y cambia la orientación de la cámara. Luego cierra el video y vuelve a abrirlo.

Cada vez que la miras gasta batería de la cerradura. La miniatura de un panel no enciende la cámara: muestra la última imagen que viste, o nada. Por lo mismo, no actives **Precargar transmisión** ni la agregues a Frigate u otro grabador.

## Ejemplo

En el [README en inglés](README.md#example) hay un ejemplo de automatización.

## Si algo falla

| Qué ves | Qué hacer |
|---|---|
| "Reintentando configuración" | Tuya todavía se está conectando. Reintenta solo. Si sigue así, revisa la integración Tuya |
| No hay entidades | Revisa que la categoría sea `videolock`. Si acabas de agregar la cerradura a Tuya, recarga **Tuya Lock** |
| Todo está no disponible, salvo **Puerta** | La cerradura está desconectada en Tuya. Revisa su batería y su Wi-Fi, y toca el teclado para despertarla |
| La batería funciona, las aperturas no | Abre un issue con el modelo y lo que muestra la app |

## Ayúdanos a probarla

Cuéntanos en un [issue](https://github.com/felipegodoycc/ha-tuya-lock/issues) si funciona en tu cerradura, con su `product_id` y qué entidades funcionan.

Los diagnósticos pueden tener datos privados. **No publiques** `id`, `terminal_id`, `local_key` ni los valores de campos sobre contraseñas, claves o registros.

Usa partes internas de la integración oficial de Tuya, así que una actualización de Home Assistant puede romperla hasta que la adaptemos. Este proyecto no está afiliado a Tuya ni a Home Assistant.

## Licencia

[MIT](LICENSE)

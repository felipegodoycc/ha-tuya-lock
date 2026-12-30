<p align="center"><img src="custom_components/tuya_lock/brand/icon.png" width="128" alt=""></p>

<h1 align="center">Tuya Lock for Home Assistant</h1>

<p align="center">Battery, unlocks and alarms from your Tuya video lock, using the Tuya connection you already have.</p>

<p align="center">
<a href="https://github.com/felipegodoycc/ha-tuya-lock/actions/workflows/validate.yml"><img src="https://github.com/felipegodoycc/ha-tuya-lock/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
<a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS custom repository"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT license"></a>
</p>

[Español](README.es.md)

> [!WARNING]
> **Early version.** On a real lock we confirmed the fingerprint and phone unlocks, the bolt, the doorbell and the camera. The other unlock methods, the alarms and the Lock entity are still to be confirmed. Do not use it as your only security alert.

## Why this exists

The Tuya app shows the battery of the lock, who opened the door and its alarms. In Home Assistant, the same lock appeared with the message *"This device has no entities"*.

The data was already there. The official Tuya integration downloads the lock with its battery and events, but:

1. It creates no entities for the `videolock` category.
2. It only asks Tuya for live updates of devices that have entities, so the unlocks never reached Home Assistant.

This integration fills those two gaps, and nothing else:

**Lock → Tuya cloud → official Tuya integration → Tuya Lock → battery, unlocks, alarms and doorbell**

You need no developer account, no keys and no second login, except for the optional remote opening.

The goal is for this to **stop being necessary**: once it is proven on real locks, we want to propose the support to the official integration.

## What you get

The entities appear on the page your lock already has. You only see the ones your model reports.

| Entity | What it tells you |
|---|---|
| **Battery** | Percentage left |
| **Unlock** (event) | How it was opened: fingerprint, password, card, face, palm, eye, temporary or dynamic password, key, phone, voice or from inside. `user_id` has the number of the user in the lock |
| **Alarm** (event) | Wrong fingerprint, password, card or face, bolt problems, door left open, key inserted, high temperature, low battery or duress |
| **Doorbell** (event) | Someone rang |
| **Bolt** | Locked or unlocked, as the lock reports it |
| **Door** | Open or closed. Only if you choose a door sensor, see below |
| **Lock** | State, last unlock, and opening with a PIN. Only if you set up remote opening, and **disabled** at first |
| **Camera** | Live video. **Disabled** at first |

### What it does not do

- **It does not lock the door.** On the lock we tested, the Tuya command to lock it *opened* it, so this integration never sends it.
- It does not open the door unless you set up remote opening.
- The lock does not know if the door is physically open. For that you need a sensor on the door.
- It does not read or change passwords, fingerprints or cards.
- It does not have the app settings, such as volume or language: Tuya does not send them through this connection.
- It shows the user number, not the name you gave it in the app.

## Requirements

- Home Assistant 2026.12.4 or later.
- The official [Tuya integration](https://www.home-assistant.io/integrations/tuya/) working, with your lock in it.
- A lock of the `videolock` category. To check, open the lock in Home Assistant, choose **Download diagnostics** and look for `"category"`.

## Install

1. In HACS, open the menu ⋮ → **Custom repositories**, add `https://github.com/felipegodoycc/ha-tuya-lock` as **Integration** and download **Tuya Lock**.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and choose **Tuya Lock**. There is nothing to fill in.
4. Open your lock from the **Tuya** integration. The entities are there.

Without HACS: copy `custom_components/tuya_lock` to the `custom_components` folder of your configuration and follow from step 2.

## Add a door sensor

If you have an open/close sensor on the door, of any brand, it can be part of the lock:

1. Go to **Settings → Devices & services → Tuya Lock → Configure → Door sensor**.
2. Choose the sensor.

**Door** appears on the lock and follows that sensor. If the sensor fails, Door shows as unavailable instead of closed. If you rename the entity of the sensor, choose it again. It works with one lock.

## Remote opening (optional)

> [!CAUTION]
> The keys of this section can open your home. They are stored in the configuration of Home Assistant and in its backups, not encrypted by this integration.

1. In [iot.tuya.com](https://iot.tuya.com), make a cloud project in the data center of your account, link your app account and turn on **Smart Lock Open Service**. The trial has to be renewed from time to time.
2. Go to **Tuya Lock → Configure → Remote opening**, write the Access ID, the Access Secret and a new PIN of 6 to 8 digits. It asks Tuya if your lock can be opened, without opening it.
3. In the page of the lock, enable the **Lock** entity.

- Every opening needs the PIN. After 5 wrong ones it waits 5 minutes.
- If you set a **default code** in the options of the entity, Home Assistant fills in the PIN for everyone. Do not use it if you want the PIN to protect you.
- If an automation has the PIN, anyone who can see the automation can see it. Home Assistant also includes it in its internal event for the action.
- Do not share the entity with voice or AI assistants.
- It never tries twice. If it can not confirm the opening, check the door.
- To turn it off, save the three fields empty and delete the project in Tuya.

## Camera

It asks for the video with the connection of the official integration, so it needs no keys. It works on the lock we tested, but Tuya may refuse it for other models.

1. On the page of the lock, enable the **Camera** entity.
2. Open it to see the live video. The lock can take a few seconds to wake up.
3. If the image is sideways, open the settings of the entity (the gear) and change the camera orientation. Then close the video and open it again.

Each view uses the battery of the lock. The thumbnail on a dashboard does not start the camera: it shows the last image you saw, or nothing. For the same reason, do not turn on **Preload stream**, and do not add it to Frigate or another recorder.

## Example

A notification when someone opens with a fingerprint. Change the two entities for yours:

```yaml
triggers:
  - trigger: state
    entity_id: event.front_door_unlock
    not_from: unavailable
conditions:
  - condition: state
    entity_id: event.front_door_unlock
    attribute: event_type
    state: fingerprint
actions:
  - action: notify.mobile_app_my_phone
    data:
      message: "Door opened by user {{ trigger.to_state.attributes.user_id }}"
```

## If something fails

| What you see | What to do |
|---|---|
| "Retrying setup" | Tuya is still connecting. It tries again by itself. If it stays, check the Tuya integration |
| No entities | Check that the category is `videolock`. If you just added the lock to Tuya, reload **Tuya Lock** |
| Everything is unavailable except **Door** | The lock is offline in Tuya. Check its battery and Wi-Fi, then touch the keypad to wake it |
| Battery works, unlocks do not | Open an issue with the model and what the app shows |

## Help us test it

Tell us in an [issue](https://github.com/felipegodoycc/ha-tuya-lock/issues) if it works on your lock, with its `product_id` and which entities work.

Diagnostics can have private data. **Do not publish** `id`, `terminal_id`, `local_key` or the values of fields about passwords, keys or records.

It uses internal parts of the official Tuya integration, so a Home Assistant update can break it until we adapt it. This project is not affiliated with Tuya or Home Assistant.

## License

[MIT](LICENSE)

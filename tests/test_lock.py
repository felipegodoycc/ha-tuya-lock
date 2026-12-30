"""Exercise the SDK report path without connecting to Tuya."""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from tuya_sharing import CustomerDevice, Manager
from tuya_sharing.mq import SharingMQ

from homeassistant.components.tuya.coordinator import DeviceListener
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr, entity_registry as er

pytestmark = pytest.mark.asyncio


@pytest.fixture
def lock(hass, enable_custom_integrations, monkeypatch):
    import custom_components
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setattr(custom_components, "__path__", [str(root / "custom_components")])
    hass.config.components.add("tuya")
    source = MockConfigEntry(domain="tuya", state=ConfigEntryState.LOADED)
    source.add_to_hass(hass)
    listener = source.runtime_data = DeviceListener(hass, source)
    manager = listener.manager = Manager.__new__(Manager)
    manager.device_listeners = {listener}
    status = dict(residual_electricity=75, closed_opened="closed", unlock_fingerprint=9,
                  unlock_card=2, open_inside=True, alarm_lock="wrong_card",
                  hijack=True, doorbell=True)
    device = CustomerDevice(id="abc", category="videolock", online=True, set_up=False,
                            support_local=False, status=status, status_range=dict.fromkeys(status))
    manager.device_map = {device.id: device}
    manager.mq = SharingMQ(None, [], [])
    manager.mq.mq_config = Mock(dev_topic="lock/{devId}")
    manager.mq.client = Mock()
    registered = dr.async_get(hass).async_get_or_create(
        config_entry_id=source.entry_id, identifiers={("tuya", device.id)}, name="Front"
    )
    entry = MockConfigEntry(domain="tuya_lock")
    entry.add_to_hass(hass)
    return entry, source, manager, device, registered


async def test_wait_for_client(hass, lock):
    entry, _, manager, device, _ = lock
    manager.mq.client = None
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert not device.set_up
    assert not manager.mq.device


async def test_subscription(hass, lock):
    entry, source, manager, device, _ = lock
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.config_entries.async_reload(entry.entry_id)
    assert device.set_up
    assert manager.mq.device == [device]
    manager.mq.client.subscribe.assert_called_once_with("lock/abc/sta")
    with patch.object(hass.config_entries, "async_schedule_reload") as schedule:
        source._async_set_state(hass, ConfigEntryState.UNLOAD_IN_PROGRESS, None)
        schedule.assert_called_once_with(entry.entry_id)


async def test_reports(hass, lock):
    entry, _, manager, device, registered = lock
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert len(entities) == 5
    assert all(entity.device_id == registered.id for entity in entities)
    ids = {entity.translation_key: entity.entity_id for entity in entities}

    def state(key):
        return hass.states.get(ids[key])

    async def report(**values):
        items = [{"code": k, "value": v} for k, v in values.items()]
        await hass.async_add_executor_job(manager._on_device_report, device.id, items)
        await hass.async_block_till_done()

    assert state("battery").state == "75"
    assert state("bolt").state == "off"
    await report(closed_opened="opened")
    assert state("bolt").state == "on"
    await report(closed_opened="closed")
    assert state("bolt").state == "off"
    await report(closed_opened="unknown")
    assert state("bolt").state == "unknown"
    for key in ("unlock", "alarm", "doorbell"):
        assert state(key).state == "unknown"
    await report(residual_electricity=-1)
    assert state("battery").state == "unknown"
    await report(unlock_fingerprint=4, unlock_card=1, alarm_lock="wrong_card", doorbell=True)
    for key in ("unlock", "alarm", "doorbell"):
        assert state(key).state == "unknown"
    await report(unlock_fingerprint=4, open_inside=False)
    first = state("unlock")
    assert first.attributes["event_type"] == "fingerprint"
    assert first.attributes["user_id"] == 4
    await report(unlock_fingerprint=4)
    assert state("unlock").state != first.state
    await report(open_inside=True)
    assert state("unlock").attributes["event_type"] == "inside"
    assert "user_id" not in state("unlock").attributes
    await report(alarm_lock="unexpected")
    assert state("alarm").attributes["event_type"] == "other"
    assert state("alarm").attributes["code"] == "unexpected"
    await report(alarm_lock="wrong_card", hijack=True, doorbell=True)
    assert state("alarm").attributes["event_type"] == "hijack"
    assert state("doorbell").attributes["event_type"] == "ring"


async def test_door_sensor(hass, lock):
    entry, _, _, device, registered = lock
    assert await hass.config_entries.async_setup(entry.entry_id)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"door_sensor": "binary_sensor.zigbee"}
    )
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    door = registry.async_get_entity_id("binary_sensor", "tuya_lock", "tuya.abcdoor")
    assert registry.async_get(door).device_id == registered.id
    assert hass.states.get(door).state == "unavailable"
    device.online = False
    for value, expected in (("on", "on"), ("off", "off"), ("unknown", "unavailable")):
        hass.states.async_set("binary_sensor.zigbee", value)
        await hass.async_block_till_done()
        assert hass.states.get(door).state == expected

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(flow["flow_id"], {})
    await hass.async_block_till_done()
    assert not entry.options
    state = hass.states.get(door)
    assert state is None or state.attributes.get("restored")

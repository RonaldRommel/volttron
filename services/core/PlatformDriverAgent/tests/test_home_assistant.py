# -*- coding: utf-8 -*- {{{
# ===----------------------------------------------------------------------===
#
#                 Component of Eclipse VOLTTRON
#
# ===----------------------------------------------------------------------===
#
# Copyright 2023 Battelle Memorial Institute
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may not
# use this file except in compliance with the License. You may obtain a copy
# of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.
#
# ===----------------------------------------------------------------------===
# }}}

import json
import logging
import pytest
import gevent

from volttron.platform.agent.known_identities import (
    PLATFORM_DRIVER,
    CONFIGURATION_STORE,
)
from volttron.platform import get_services_core
from volttron.platform.agent import utils
from volttron.platform.keystore import KeyStore
from volttrontesting.utils.platformwrapper import PlatformWrapper

utils.setup_logging()
logger = logging.getLogger(__name__)

# To run these tests, create a helper toggle named volttrontest in your Home Assistant instance.
# This can be done by going to Settings > Devices & services > Helpers > Create Helper > Toggle
HOMEASSISTANT_TEST_IP = "127.0.0.1"
ACCESS_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiIyYmM1YzUzOWIxMjE0MWIzYWY3NTBiNDI0NDg3M2RlZiIsImlhdCI6MTc3NTk0MjA1NCwiZXhwIjoyMDkxMzAyMDU0fQ.DSWyz1iHB6b4vHG5jm3ULK1J1CUyY4OO_muDllKKKdI"
PORT = "8123"

skip_msg = "Some configuration variables are not set. Check HOMEASSISTANT_TEST_IP, ACCESS_TOKEN, and PORT"

# Skip tests if variables are not set
pytestmark = pytest.mark.skipif(
    not (HOMEASSISTANT_TEST_IP and ACCESS_TOKEN and PORT),
    reason=skip_msg
)
HOMEASSISTANT_DEVICE_TOPIC = "devices/home_assistant"


# Get the point which will should be off
def test_get_point(volttron_instance, config_store):
    agent = volttron_instance.dynamic_agent
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'get_point', 'home_assistant', 'bool_state').get(timeout=20)
    assert result in [0, 1, 'on', 'off'], f"Unexpected result: {result}"


# The default value for this fake light is 3. If the test cannot reach out to home assistant,
# the value will default to 3 making the test fail.
def test_data_poll(volttron_instance: PlatformWrapper, config_store):
    expected_values = [{'bool_state': 0}, {'bool_state': 1}]
    agent = volttron_instance.dynamic_agent
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'scrape_all', 'home_assistant').get(timeout=20)
    assert result in expected_values, "The result does not match the expected result."


# Turn on the light. Light is automatically turned off every 30 seconds to allow test to turn
# it on and receive the correct value.
def test_set_point(volttron_instance, config_store):
    expected_values = {'bool_state': 1}
    agent = volttron_instance.dynamic_agent
    agent.vip.rpc.call(PLATFORM_DRIVER, 'set_point', 'home_assistant', 'bool_state', 1)
    gevent.sleep(10)
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'scrape_all', 'home_assistant').get(timeout=20)
    assert result == expected_values, "The result does not match the expected result."


# Test getting the current state of the cover
def test_get_cover_point(volttron_instance, cover_config_store):
    agent = volttron_instance.dynamic_agent
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'get_point', 'home_assistant_cover', 'cover_state').get(timeout=20)
    assert result in ['open', 'closed', 'opening', 'closing'], f"Unexpected cover state: {result}"


# Test scraping all cover points
def test_scrape_cover(volttron_instance, cover_config_store):
    agent = volttron_instance.dynamic_agent
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'scrape_all', 'home_assistant_cover').get(timeout=20)
    assert 'cover_state' in result, "cover_state not found in scrape result"


# Test setting cover state to open
def test_set_cover_state(volttron_instance, cover_config_store):
    agent = volttron_instance.dynamic_agent
    agent.vip.rpc.call(PLATFORM_DRIVER, 'set_point', 'home_assistant_cover', 'cover_state', 'open')
    gevent.sleep(10)
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'scrape_all', 'home_assistant_cover').get(timeout=20)
    assert result.get('cover_state') == 'open', f"Expected open, got {result.get('cover_state')}"


# Test setting cover position
def test_set_cover_position(volttron_instance, cover_config_store):
    agent = volttron_instance.dynamic_agent
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'scrape_all', 'home_assistant_cover').get(timeout=20)
    position = result.get('cover_position')
    assert position is not None, "cover_position not found in scrape result"
    assert 0 <= position <= 100, f"Position {position} is not in valid range 0-100"
    
# Test invalid cover state raises error
def test_set_cover_invalid_state(volttron_instance, cover_config_store):
    agent = volttron_instance.dynamic_agent
    with pytest.raises(Exception):
        agent.vip.rpc.call(PLATFORM_DRIVER, 'set_point', 'home_assistant_cover', 'cover_state', 'invalid').get(timeout=20)


# Test invalid cover position raises error
def test_set_cover_invalid_position(volttron_instance, cover_config_store):
    agent = volttron_instance.dynamic_agent
    with pytest.raises(Exception):
        agent.vip.rpc.call(PLATFORM_DRIVER, 'set_point', 'home_assistant_cover', 'cover_position', 150).get(timeout=20)


# ============ FAN TESTS ============

def test_get_fan_point(volttron_instance, fan_config_store):
    agent = volttron_instance.dynamic_agent
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'get_point', 'home_assistant_fan', 'fan_state').get(timeout=20)
    assert result in [0, 1, 'on', 'off'], f"Unexpected fan state: {result}"

def test_scrape_fan(volttron_instance, fan_config_store):
    agent = volttron_instance.dynamic_agent
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'scrape_all', 'home_assistant_fan').get(timeout=20)
    assert 'fan_state' in result, "fan_state not found in scrape result"

def test_set_fan_state(volttron_instance, fan_config_store):
    agent = volttron_instance.dynamic_agent
    agent.vip.rpc.call(PLATFORM_DRIVER, 'set_point', 'home_assistant_fan', 'fan_state', 1)
    gevent.sleep(10)
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'scrape_all', 'home_assistant_fan').get(timeout=20)
    assert result.get('fan_state') == 1, f"Expected 1, got {result.get('fan_state')}"

def test_set_fan_invalid_state(volttron_instance, fan_config_store):
    agent = volttron_instance.dynamic_agent
    with pytest.raises(Exception):
        agent.vip.rpc.call(PLATFORM_DRIVER, 'set_point', 'home_assistant_fan', 'fan_state', 5).get(timeout=20)

# ============ LOCK TESTS ============

def test_get_lock_point(volttron_instance, lock_config_store):
    agent = volttron_instance.dynamic_agent
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'get_point', 'home_assistant_lock', 'lock_state').get(timeout=20)
    assert result in [0, 1, 'locked', 'unlocked'], f"Unexpected lock state: {result}"

def test_scrape_lock(volttron_instance, lock_config_store):
    agent = volttron_instance.dynamic_agent
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'scrape_all', 'home_assistant_lock').get(timeout=20)
    assert 'lock_state' in result, "lock_state not found in scrape result"

def test_set_lock_state(volttron_instance, lock_config_store):
    agent = volttron_instance.dynamic_agent
    agent.vip.rpc.call(PLATFORM_DRIVER, 'set_point', 'home_assistant_lock', 'lock_state', 1)
    gevent.sleep(10)
    result = agent.vip.rpc.call(PLATFORM_DRIVER, 'scrape_all', 'home_assistant_lock').get(timeout=20)
    assert result.get('lock_state') == 1, f"Expected 1, got {result.get('lock_state')}"

def test_set_lock_invalid_state(volttron_instance, lock_config_store):
    agent = volttron_instance.dynamic_agent
    with pytest.raises(Exception):
        agent.vip.rpc.call(PLATFORM_DRIVER, 'set_point', 'home_assistant_lock', 'lock_state', 5).get(timeout=20)


# ============ FAN FIXTURE ============

@pytest.fixture(scope="module")
def fan_config_store(volttron_instance, platform_driver):
    capabilities = [{"edit_config_store": {"identity": PLATFORM_DRIVER}}]
    volttron_instance.add_capabilities(volttron_instance.dynamic_agent.core.publickey, capabilities)

    registry_config = "homeassistant_fan_test.json"
    registry_obj = [{
        "Entity ID": "fan.test_fan_volttron",
        "Entity Point": "state",
        "Volttron Point Name": "fan_state",
        "Units": "On / Off",
        "Units Details": "off: 0, on: 1",
        "Writable": True,
        "Starting Value": 0,
        "Type": "int",
        "Notes": "test fan state"
    }]

    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE, "manage_store", PLATFORM_DRIVER,
                                                 registry_config, json.dumps(registry_obj), config_type="json")
    gevent.sleep(2)

    driver_config = {
        "driver_config": {"ip_address": HOMEASSISTANT_TEST_IP, "access_token": ACCESS_TOKEN, "port": PORT},
        "driver_type": "home_assistant",
        "registry_config": f"config://{registry_config}",
        "timezone": "US/Pacific",
        "interval": 30,
    }

    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE, "manage_store", PLATFORM_DRIVER,
                                                 "devices/home_assistant_fan", json.dumps(driver_config), config_type="json")
    gevent.sleep(2)
    yield platform_driver

    print("Wiping out fan store.")
    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE, "manage_delete_store", PLATFORM_DRIVER)
    gevent.sleep(0.1)


# ============ LOCK FIXTURE ============

@pytest.fixture(scope="module")
def lock_config_store(volttron_instance, platform_driver):
    capabilities = [{"edit_config_store": {"identity": PLATFORM_DRIVER}}]
    volttron_instance.add_capabilities(volttron_instance.dynamic_agent.core.publickey, capabilities)

    registry_config = "homeassistant_lock_test.json"
    registry_obj = [{
        "Entity ID": "lock.test_lock_volttron",
        "Entity Point": "state",
        "Volttron Point Name": "lock_state",
        "Units": "locked / unlocked",
        "Units Details": "unlocked: 0, locked: 1",
        "Writable": True,
        "Starting Value": 0,
        "Type": "int",
        "Notes": "test lock state"
    }]

    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE, "manage_store", PLATFORM_DRIVER,
                                                 registry_config, json.dumps(registry_obj), config_type="json")
    gevent.sleep(2)

    driver_config = {
        "driver_config": {"ip_address": HOMEASSISTANT_TEST_IP, "access_token": ACCESS_TOKEN, "port": PORT},
        "driver_type": "home_assistant",
        "registry_config": f"config://{registry_config}",
        "timezone": "US/Pacific",
        "interval": 30,
    }

    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE, "manage_store", PLATFORM_DRIVER,
                                                 "devices/home_assistant_lock", json.dumps(driver_config), config_type="json")
    gevent.sleep(2)
    yield platform_driver

    print("Wiping out lock store.")
    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE, "manage_delete_store", PLATFORM_DRIVER)
    gevent.sleep(0.1)


@pytest.fixture(scope="module")
def config_store(volttron_instance, platform_driver):

    capabilities = [{"edit_config_store": {"identity": PLATFORM_DRIVER}}]
    volttron_instance.add_capabilities(volttron_instance.dynamic_agent.core.publickey, capabilities)

    registry_config = "homeassistant_test.json"
    registry_obj = [{
        "Entity ID": "input_boolean.volttrontest",
        "Entity Point": "state",
        "Volttron Point Name": "bool_state",
        "Units": "On / Off",
        "Units Details": "off: 0, on: 1",
        "Writable": True,
        "Starting Value": 3,
        "Type": "int",
        "Notes": "lights hallway"
    }]

    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE,
                                                 "manage_store",
                                                 PLATFORM_DRIVER,
                                                 registry_config,
                                                 json.dumps(registry_obj),
                                                 config_type="json")
    gevent.sleep(2)
    # driver config
    driver_config = {
        "driver_config": {"ip_address": HOMEASSISTANT_TEST_IP, "access_token": ACCESS_TOKEN, "port": PORT},
        "driver_type": "home_assistant",
        "registry_config": f"config://{registry_config}",
        "timezone": "US/Pacific",
        "interval": 30,
    }

    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE,
                                                 "manage_store",
                                                 PLATFORM_DRIVER,
                                                 HOMEASSISTANT_DEVICE_TOPIC,
                                                 json.dumps(driver_config),
                                                 config_type="json"
                                                 )
    gevent.sleep(2)

    yield platform_driver

    print("Wiping out store.")
    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE, "manage_delete_store", PLATFORM_DRIVER)
    gevent.sleep(0.1)


@pytest.fixture(scope="module")
def cover_config_store(volttron_instance, platform_driver):

    capabilities = [{"edit_config_store": {"identity": PLATFORM_DRIVER}}]
    volttron_instance.add_capabilities(volttron_instance.dynamic_agent.core.publickey, capabilities)

    registry_config = "homeassistant_cover_test.json"
    registry_obj = [
        {
            "Entity ID": "cover.test_cover_volttron_2",
            "Entity Point": "state",
            "Volttron Point Name": "cover_state",
            "Units": "open/closed",
            "Units Details": "open, closed, opening, closing",
            "Writable": True,
            "Starting Value": "closed",
            "Type": "str",
            "Notes": "test cover state"
        },
        {
            "Entity ID": "cover.test_cover_volttron_2",
            "Entity Point": "position",
            "Volttron Point Name": "cover_position",
            "Units": "%",
            "Units Details": "0-100",
            "Writable": True,
            "Starting Value": 0,
            "Type": "int",
            "Notes": "test cover position"
        }
    ]

    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE,
                                                 "manage_store",
                                                 PLATFORM_DRIVER,
                                                 registry_config,
                                                 json.dumps(registry_obj),
                                                 config_type="json")
    gevent.sleep(2)

    driver_config = {
        "driver_config": {"ip_address": HOMEASSISTANT_TEST_IP, "access_token": ACCESS_TOKEN, "port": PORT},
        "driver_type": "home_assistant",
        "registry_config": f"config://{registry_config}",
        "timezone": "US/Pacific",
        "interval": 30,
    }

    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE,
                                                 "manage_store",
                                                 PLATFORM_DRIVER,
                                                 "devices/home_assistant_cover",
                                                 json.dumps(driver_config),
                                                 config_type="json"
                                                 )
    gevent.sleep(2)

    yield platform_driver

    print("Wiping out cover store.")
    volttron_instance.dynamic_agent.vip.rpc.call(CONFIGURATION_STORE, "manage_delete_store", PLATFORM_DRIVER)
    gevent.sleep(0.1)


@pytest.fixture(scope="module")
def platform_driver(volttron_instance):
    # Start the platform driver agent which would in turn start the bacnet driver
    platform_uuid = volttron_instance.install_agent(
        agent_dir=get_services_core("PlatformDriverAgent"),
        config_file={
            "publish_breadth_first_all": False,
            "publish_depth_first": False,
            "publish_breadth_first": False,
        },
        start=True,
    )
    gevent.sleep(2)  # wait for the agent to start and start the devices
    assert volttron_instance.is_agent_running(platform_uuid)
    yield platform_uuid

    volttron_instance.stop_agent(platform_uuid)
    if not volttron_instance.debug_mode:
        volttron_instance.remove_agent(platform_uuid)

from pathlib import Path
import pytest
import yaml

from core.device_bridge import DeviceBridge, DeviceConfig
from core.sensor_injector import SensorInjector
from core.telemetry_profiler import TelemetryProfiler
import logging
from reports.report_generator import write_worker_report, merge_worker_reports

ROOT_DIR = Path(__file__).resolve().parents[1]
#Path(__file__).resolve() gives absolute path ie /Users/vinayvarmasagi/Downloads/sensor_eval_framework/tests/conftest.py
#.parents[0] is /Users/vinayvarmasagi/Downloads/sensor_eval_framework/tests
#.parents[1] is /Users/vinayvarmasagi/Downloads/sensor_eval_framework
#as you go above .[0] , .[1] - it goes above and one folder and strips of the below folder.

#below runs when conftest.py file is loaded
#the below is also kind of an autouse fixture but doesnt have parameter usage, runs for every test in its scope
#This runs at module load time (once, when conftest.py is imported), not as a fixture at all currently.
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# Define this hook ONCE, and register all your custom flags inside it
#parser is a built-in Python object (specifically an instance of pytest.Parser), NOT a fixture.
#pytest_addoption(parser) is a startup hook: It runs at the very beginning—before pytest even reads your command-line flags or knows what fixtures exist. Because fixtures haven't been initialized yet, pytest creates its internal Parser object and passes it directly into this hook function so you can register your custom --env and --device flags.
#Simple Rule of Thumb
#• If a function has @pytest.fixture above it, its arguments (request, env_name, device_bridge) are other fixtures.
#• If a function starts with pytest_ without @pytest.fixture (like pytest_addoption(parser)), it is a pytest lifecycle hook, and its arguments are internal pytest objects handed to you by the framework.
def pytest_addoption(parser):
    parser.addoption(
        "--env",
        action="store",
        default="dev",
        choices=["dev", "qa", "release"],
        help="Target configuration environment: dev, qa, or release",
    )
    parser.addoption(
        "--device",
        action="store",
        default="watch_s10",
        help="Target device key from config/<env>/devices_<env>.yaml",
    )

#the below is not used anywhere in this project but for self reference
#autouse=True tells pytest to automatically run that fixture for every test—without you having to manually list its name as an argument in every single def test_...() function
#With autouse=True (Automatic) - Your test signature(no need to pass the fixture name in every test - like test_calorie(reset_device_between_tests) ) stays clean, yet the cleanup still runs automatically after every test:
#by default is function scope hence it runs before every test
"""
@pytest.fixture(autouse=True)
def reset_device_between_tests(device_bridge):
    yield  # Wait for the current test to finish
    # Teardown after EVERY test before the next test begins:
    device_bridge.restart_health_daemon()   # Clears lingering algorithm state & RAM
    device_bridge.wait_for_baseline_idle()  # Polls until CPU < 5% and skin/chip temp cools
"""
##config is the pytest config object, which gives you access to CLI options.
#request is another pytest fixture which has access to global settings, test session, test function being run etc
#2. request.config (Config Object): A property on request representing pytest's session-wide configuration (including everything parsed from pytest.ini and the command-line flags registered via pytest_addoption).
#1. .getoption("--env") (Lookup Method): Retrieves the exact string value passed to --env in the terminal (e.g., "qa"), or falls back to the default you defined ("dev") if nothing was typed.
#• request.node.name: Getting the exact name of the test currently running (useful for naming log files or screenshots after the test).
#• request.param: Receiving the current value when parametrizing a fixture directly (@pytest.fixture(params=[...])).
@pytest.fixture(scope="session")
def env_name(request):
    return request.config.getoption("--env")


@pytest.fixture(scope="session")
def thresholds(env_name):
    """Loads config/<env>/thresholds_<env>.yaml dynamically based on --env."""
    path = ROOT_DIR / "config" / env_name / f"thresholds_{env_name}.yaml"
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
    #Adding encoding="utf-8" is a defensive coding best practice (and is actually flagged as a warning by linters like pylint and ruff if omitted) because it eliminates cross-platform "works on my Mac" text bugs.
    #without encoding some OS may fail if there are any chars like degree etc - this prevents crashing when there are special symbols

@pytest.fixture(scope="session")
def device_profile(request, env_name):
    """Loads the selected device dict from config/<env>/devices_<env>.yaml."""
    device_key = request.config.getoption("--device")
    path = ROOT_DIR / "config" / env_name / f"devices_{env_name}.yaml"
    with open(path, "r", encoding="utf-8") as f:
        devices_cfg = yaml.safe_load(f)["devices"]
        print("devices_cfg is",devices_cfg)
        #output is {'watch_s10': {'name': 'Apple Watch Series 10 (46mm)', 'udid': '00008310-001A2B3C4D5E6F00', 'os_version': 'watchOS 11.2', 'architecture': 'arm64_32', 'simulated': True}, 'watch_ultra2': {'name': 'Apple Watch Ultra 2', 'udid': '00008310-009F8E7D6C5B4A00', 'os_version': 'watchOS 11.2', 'architecture': 'arm64_32', 'simulated': True}}

    if device_key not in devices_cfg:
        raise ValueError(f"Unknown device '{device_key}'. Available: {list(devices_cfg.keys())}")
    #here user has not provided value among the expected values - hence valueError.
    #without raising error, it gives key error and it would fail paritally in other tests, if we catch here and fail - it fails in setup and stops execution
    #shows user the list of available devices to execute in terminal

    return {"key": device_key, **devices_cfg[device_key]}
    #this returns one unified dictionary along with device key , because usually device key doesnt exist in devices_cfg[device_key] dictionary


@pytest.fixture(scope="session")
def device_bridge(device_profile):
    """Initializes hardware bridge using the already-loaded device_profile fixture."""
    cfg = DeviceConfig(**device_profile)
    bridge = DeviceBridge(cfg)
    bridge.connect()
    readiness = bridge.check_thermal_and_battery_readiness()
    assert readiness["ready"], f"Device {device_profile['key']} failed pre-flight readiness check"

    yield bridge
    bridge.disconnect()
#Reusing the single device_bridge avoids slow USB/SSH reconnection overhead before every test.


@pytest.fixture
def sensor_injector(device_bridge):
    return SensorInjector(device_bridge)


@pytest.fixture
def telemetry_profiler(device_bridge):
    return TelemetryProfiler(device_bridge)

#how we are using both above fixtures -
#device_bridge holds the live connection state (e.g., self.connected = True, the device's udid, and the methods to send commands to the watch). Instead of making SensorInjector and TelemetryProfiler each open their own separate connections—which would conflict on a single physical Apple Watch—we pass the one already-connected device_bridge object into both of them so they share that active link.
#Function Scope?
#Because device_bridge stays connected once for the whole session, each individual test function (test_running_vo2, test_hiit_workout, etc.) needs a clean slate to:
#1. Stream one specific workout dataset (sensor_injector) while recording one specific set of RAM/CPU/battery metrics (telemetry_profiler).
#2. Finish the test and assert those metrics.
#3. Throw away those two objects so the next test function starts with zero leftover sensor frames or RAM numbers from the previous workout.
#The Architectural Payoff: Because the framework is cleanly separated behind DeviceBridge, swapping simulated: True to simulated: False (and plugging in real xcrun/devicectl subprocess commands inside device_bridge.py) requires zero changes to conftest.py, evaluators/, or tests/test_workout_algos.py.

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" and rep.failed:
        bridge = item.funcargs.get("device_bridge")
        if bridge:
            artifacts_dir = ROOT_DIR / "reports" / "artifacts"
            artifacts_dir.mkdir(parents=True, exist_ok=True)
            bridge.collect_sysdiagnose(str(artifacts_dir))
#This hook is an automatic "black box flight recorder" for your test suite: whenever a test fails during execution, it immediately grabs the live Apple Watch connection and downloads diagnostic logs (sysdiagnose) before the device resets.
#@pytest.hookimpl stands for "hook implementation."
#remember usually hooks doesnt have decorators right - but here we have because we want to add custom code to already existing pytest hook
#Putting @pytest.hookimpl above your function tells pytest's plugin manager (pluggy): "I am plugging custom code into your built-in pytest_runtest_makereport event."

@pytest.fixture(scope="session")
def worker_results(request):
    """Collects test result dicts inside one worker and flushes them to disk at session end."""
    results = []
    yield results

    # Runs when this worker finishes all its assigned tests:
    worker_id = getattr(request.config, "workerinput", {}).get("workerid", "master")
    if results:
        write_worker_report(results, worker_id=worker_id, output_dir=str(ROOT_DIR / "reports"))


def pytest_sessionfinish(session, exitstatus):
    """Runs once at the very end; only the main controller merges worker files."""
    if not hasattr(session.config, "workerinput"):
        merge_worker_reports(output_dir=str(ROOT_DIR / "reports"))

#pytest -v is verbose else without it , it just prints like pytest compresses results into single characters per test (. for pass, F for fail, s for skipped):
#pytest -s is for printing print statements, if tests passed by default print statements are skipped. with -s those are also printed even if tests pass
# -k "calorie": Runs only tests whose name contains "calorie".
## Run ONLY smoke tests (fast PR check) - pytest -v -m smoke
# Run everything EXCEPT slow performance tests - pytest -v -m "not performance"
# Combine markers with 'and' / 'or' - pytest -v -m "smoke or performance"

#singleton vs lazy initialization
#env_name, thresholds, device_profile, device_bridge all are singleton(only one instance - instance created once when the first time the fixture is called and then the subsequent tests gets it from the first cached) and lazy (since the fixture executes only when a tests ask for it not when conftest.py is imported). conftest.py is imported during startup
#sensor_injector  , telemetry_profile are lazy but not singleton as they are function scoped and each tests gets its own and each other never bleed into one other test
#One small nuance if you ever use pytest-xdist with -n 4 for parallel workers: scope="session" creates one singleton per worker process, not one shared across all 4 workers.



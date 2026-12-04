# IronPython, executed by Renode.
import clr
import json
import time
from System import UInt32
from System.IO import File
from Antmicro.Renode.Core import EmulationManager
from Antmicro.Renode.Utilities import TypeManager

clr.AddReference(TypeManager.Instance.GetTypeByName(
    "Antmicro.Renode.Peripherals.Miscellaneous.ThaiProfileObserver").Assembly)
from Antmicro.Renode.Peripherals.Miscellaneous import ThaiProfileObserver

machine = monitor.Machine
bus = machine.SystemBus
cpu = machine["sysbus.cpu"]
case = json.loads(File.ReadAllText("/case/config.json"))
symbols = json.loads(File.ReadAllText("/bench/symbols.json"))
addresses = ("benchmark", "mark", "finished", "call", "returned", "flush_buffer")
ThaiProfileObserver.Attach(machine, cpu, *([UInt32(symbols[name]) for name in addresses] + [case["detail"]]))
EmulationManager.Instance.CurrentEmulation.StartAll()
deadline = time.time() + 55
while not cpu.IsHalted and not machine.IsPaused and time.time() < deadline:
    time.sleep(0.002)
machine.Pause()
result = dict(status=int(bus.ReadDoubleWord(0x20002ff0)), pc=int(cpu.PC.RawValue),
              halted=bool(cpu.IsHalted), cfsr=int(bus.ReadDoubleWord(0xe000ed28)),
              hfsr=int(bus.ReadDoubleWord(0xe000ed2c)))
File.WriteAllText("/out/status.json", json.dumps(result))
count = case["rows"] * case["columns"]
File.WriteAllBytes("/out/metrics.bin", bus.ReadBytes(0x20008000, count * 32, True))
File.WriteAllBytes("/out/pixels.bin", bus.ReadBytes(0x20080000, count * 4096, True))
File.WriteAllBytes("/out/cache.bin", bus.ReadBytes(0x20005000, 80, True))

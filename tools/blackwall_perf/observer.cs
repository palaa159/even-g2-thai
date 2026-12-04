using System;
using Antmicro.Renode.Core;
using Antmicro.Renode.Peripherals.CPU;

namespace Antmicro.Renode.Peripherals.Miscellaneous
{
    public static class ThaiProfileObserver
    {
        public static void Attach(IMachine machine, CortexM cpu, uint entry, uint mark, uint stop,
                                  uint call, uint returned, uint flush, bool detail)
        {
            var bus = machine.SystemBus;
            // decode, lookup, Latin bitmap, Thai hit, Thai miss, Thai bypass, release, Thai raw.
            var time = new ulong[8];
            var calls = new ulong[8];
            ulong start = 0, flushes = 0, glyphPixels = 0, bufferBytes = 0;
            int stage = -1;
            if(detail)
            {
                cpu.AddHook(call, (c, address) =>
                {
                    switch((uint)cpu.GetRegister(4).RawValue)
                    {
                        case 0x004a08f5: stage = 0; break;
                        case 0x0050d4a5: stage = 1; break;
                        case 0x0050d449: stage = 6; break;
                        case 0x0050d3f7:
                            uint descriptor = (uint)cpu.GetRegister(0).RawValue;
                            uint draw = (uint)cpu.GetRegister(1).RawValue;
                            if(draw == 0)
                            {
                                uint width = bus.ReadWord(descriptor + 6);
                                glyphPixels += width * bus.ReadWord(descriptor + 8);
                                stage = 7;
                                break;
                            }
                            uint dimensions = bus.ReadDoubleWord(draw + 4);
                            uint height = dimensions >> 16;
                            glyphPixels += (dimensions & 65535u) * height;
                            bufferBytes += (bus.ReadDoubleWord(draw + 8) & 65535u) * height;
                            uint font = bus.ReadDoubleWord(descriptor);
                            stage = 2;
                            if(font == 0x20005000)
                            {
                                uint cache = bus.ReadDoubleWord(font + 44);
                                uint slotCount = (cache >> 16) & 255u;
                                bool enabled = slotCount != 0 && (cache >> 24) == 0;
                                stage = enabled ? 4 : 5;
                                uint glyph = bus.ReadDoubleWord(descriptor + 24);
                                for(uint slot = 0; enabled && slot < slotCount; ++slot)
                                {
                                    if(bus.ReadDoubleWord(font + 48 + 8 * slot) == glyph)
                                    {
                                        stage = 3;
                                        break;
                                    }
                                }
                            }
                            break;
                        default: throw new InvalidOperationException("Unexpected guest call target");
                    }
                    start = cpu.ExecutedInstructions;
                });
                cpu.AddHook(returned, (c, address) =>
                {
                    time[stage] += cpu.ExecutedInstructions - start;
                    calls[stage]++;
                    stage = -1;
                });
                cpu.AddHook(flush, (c, address) => { flushes++; });
            }
            cpu.AddHook(mark, (c, address) =>
            {
                Console.WriteLine("THAI_PHASE {0} {1} {2} {3} {4} {5} {6}",
                    cpu.GetRegister(0).RawValue, cpu.ExecutedInstructions,
                    string.Join(",", time), string.Join(",", calls), flushes, glyphPixels, bufferBytes);
            });
            cpu.AddHook(stop, (c, address) => { cpu.IsHalted = true; });
            cpu.SetRegister(13, 0x2007f000u);
            cpu.PC = entry | 1u;
        }
    }
}

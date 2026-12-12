using System.Runtime.InteropServices;

namespace OpenBike.Ble.Windows;

/// <summary>Keeps Godot 4.7.2's window procedure from running once the app is quitting. During engine shutdown ~DisplayServerWindows
/// pumps the pending window messages (WinRTUtils::destroy_queue), and so do the C# exit waits on the main (STA) thread. A WM_TIMER that
/// matches the idle move-timer id 0, or the redraw timer of a move loop a title-bar press started, makes Godot's procedure call
/// Main::iteration() on servers it has already freed: a crash at exit (the M7 investigation, Godot's WM_TIMER branch). A quitting app
/// needs nothing more from that procedure, so <see cref="Install"/> swaps in a native one that never calls the engine: WM_CLOSE and
/// WM_SYSCOMMAND do nothing (no second close destroys the window under the renderer, no move, size or menu loop starts) and every other
/// message gets DefWindowProcW. Machine code, not a managed delegate: it still runs after Godot has shut .NET down.
/// ponytail: Godot's WM_DESTROY handler is skipped too, so each exit prints "1 RID allocations of type ...AccessibilityElement... were
/// leaked at exit" (the window's accessibility root; harmless, the process is ending). Forwarding WM_DESTROY to the old procedure needs
/// a CallWindowProcW frame in the thunk; add it if that line ever hides a real leak.</summary>
public static class QuitWindowGuard
{
    /// <summary>Makes the guard <paramref name="hwnd"/>'s window procedure for the rest of the process. False (nothing changed) when not
    /// an x64 process or a call fails.</summary>
    public static bool Install(nint hwnd)
    {
        if (hwnd == 0 || RuntimeInformation.ProcessArchitecture != Architecture.X64) return false;
        var proc = CreateProc(NativeLibrary.GetExport(NativeLibrary.Load("user32.dll"), "DefWindowProcW"));
        return proc != 0 && SetWindowLongPtrW(hwnd, -4 /* GWLP_WNDPROC */, proc) != 0;
    }

    /// <summary>An x64 window procedure (hwnd in rcx, message in edx, wParam in r8, lParam in r9): WM_CLOSE and WM_SYSCOMMAND return 0,
    /// any other message tail-jumps to <paramref name="next"/> with its arguments and stack untouched. Never freed (the app is quitting).</summary>
    public static nint CreateProc(nint next)
    {
        byte[] code = [
            0x83, 0xFA, 0x10,                   // cmp edx, 0x10 (WM_CLOSE)
            0x74, 0x14,                         // je ret0
            0x81, 0xFA, 0x12, 0x01, 0x00, 0x00, // cmp edx, 0x112 (WM_SYSCOMMAND)
            0x74, 0x0C,                         // je ret0
            0x48, 0xB8, 0, 0, 0, 0, 0, 0, 0, 0, // mov rax, next
            0xFF, 0xE0,                         // jmp rax
            0x31, 0xC0,                         // ret0: xor eax, eax
            0xC3,                               // ret
        ];
        BitConverter.TryWriteBytes(code.AsSpan(15), (long)next);
        var mem = VirtualAlloc(0, (nuint)code.Length, 0x3000 /* MEM_COMMIT | MEM_RESERVE */, 0x04 /* PAGE_READWRITE */);
        if (mem == 0) return 0;
        Marshal.Copy(code, 0, mem, code.Length);
        if (!VirtualProtect(mem, (nuint)code.Length, 0x20 /* PAGE_EXECUTE_READ */, out _)) return 0;
        FlushInstructionCache(-1 /* this process */, mem, (nuint)code.Length);
        return mem;
    }

    [DllImport("kernel32.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern nint VirtualAlloc(nint address, nuint size, uint type, uint protect);
    [DllImport("kernel32.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern bool VirtualProtect(nint address, nuint size, uint protect, out uint old);
    [DllImport("kernel32.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern bool FlushInstructionCache(nint process, nint address, nuint size);
    [DllImport("user32.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern nint SetWindowLongPtrW(nint hwnd, int index, nint value);
}

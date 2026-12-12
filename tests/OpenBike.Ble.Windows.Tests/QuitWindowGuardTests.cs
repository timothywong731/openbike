using System.Runtime.InteropServices;
using OpenBike.Ble.Windows;

namespace OpenBike.Ble.Windows.Tests;

/// <summary>A test of x64 machine code: skipped in any other process (QuitWindowGuard.Install then does nothing).</summary>
public sealed class X64FactAttribute : FactAttribute
{
    public X64FactAttribute() { if (RuntimeInformation.ProcessArchitecture != Architecture.X64) Skip = "the guard's window procedure is x64 code"; }
}

public sealed class QuitWindowGuardTests
{
    delegate nint WndProc(nint hwnd, uint msg, nint wParam, nint lParam);
    const int GwlpWndProc = -4;
    const uint WmClose = 0x0010, WmSysCommand = 0x0112, WmTimer = 0x0113, WmNcLButtonDown = 0x00A1, WmPaint = 0x000F;

    [X64Fact]
    public void Proc_IgnoresCloseAndSystemCommands_PassesEverythingElseThroughUntouched()
    {
        var calls = new List<(nint H, uint M, nint W, nint L)>();
        WndProc next = (h, m, w, l) => { calls.Add((h, m, w, l)); return 42; };
        var proc = Marshal.GetDelegateForFunctionPointer<WndProc>(QuitWindowGuard.CreateProc(Marshal.GetFunctionPointerForDelegate(next)));

        Assert.Equal(0, proc(1, WmClose, 2, 3));
        Assert.Equal(0, proc(1, WmSysCommand, 0xF010, 3)); // SC_MOVE: no move loop
        Assert.Equal(0, proc(1, WmSysCommand, 0xF060, 3)); // SC_CLOSE (Alt+F4)
        Assert.Empty(calls);

        nint h = unchecked((nint)0x1122334455667788), l = unchecked((nint)0x8877665544332211);
        Assert.Equal(42, proc(h, WmTimer, 0, l));
        Assert.Equal(42, proc(h, WmNcLButtonDown, 2, -1));
        Assert.Equal(42, proc(h, WmPaint, -5, 0));
        Assert.Equal(42, proc(h, 0x10010, 0, 0)); // the whole 32-bit message is compared, not its low byte
        Assert.Equal([(h, WmTimer, 0, l), (h, WmNcLButtonDown, 2, -1), (h, WmPaint, -5, 0), (h, 0x10010u, 0, 0)], calls);
        GC.KeepAlive(next);
    }

    [X64Fact]
    public void Install_MakesTheGuardTheWindowProcedure_ACloseNoLongerDestroysTheWindow()
    {
        var hwnd = CreateWindowExW(0, "STATIC", "QuitWindowGuardTests", 0, 0, 0, 10, 10, 0, 0, 0, 0);
        Assert.NotEqual(0, hwnd);
        try
        {
            var before = GetWindowLongPtrW(hwnd, GwlpWndProc);
            Assert.True(QuitWindowGuard.Install(hwnd));
            var guard = GetWindowLongPtrW(hwnd, GwlpWndProc);
            Assert.NotEqual(before, guard);
            Assert.NotEqual(0, guard);
            Assert.Equal(0x83, Marshal.ReadByte(guard)); // the thunk's first byte: cmp edx, WM_CLOSE
            SendMessageW(hwnd, WmClose, 0, 0); // DefWindowProc alone would destroy it
            SendMessageW(hwnd, WmSysCommand, 0xF060, 0);
            Assert.True(IsWindow(hwnd));
            Assert.Equal("QuitWindowGuardTests".Length, SendMessageW(hwnd, 0x000E, 0, 0)); // WM_GETTEXTLENGTH: the rest gets DefWindowProcW
        }
        finally { DestroyWindow(hwnd); }
        Assert.False(IsWindow(hwnd));
    }

    [DllImport("user32.dll", CharSet = CharSet.Unicode), DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    static extern nint CreateWindowExW(uint exStyle, string cls, string name, uint style, int x, int y, int w, int h, nint parent, nint menu, nint inst, nint param);
    [DllImport("user32.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern nint SendMessageW(nint hwnd, uint msg, nint wParam, nint lParam);
    [DllImport("user32.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern bool IsWindow(nint hwnd);
    [DllImport("user32.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern nint GetWindowLongPtrW(nint hwnd, int index);
    [DllImport("user32.dll"), DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern bool DestroyWindow(nint hwnd);
}

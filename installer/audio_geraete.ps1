# Pilot Funk - Windows-Audiogeraete lesen und (nur auf Wunsch) die Standardgeraete setzen.
#   audio_geraete.ps1 liste                -> JSON: alle aktiven Geraete + aktuelle Standardgeraete
#   audio_geraete.ps1 setze <Geraete-ID>   -> macht dieses Geraet zum Standard (alle Rollen)
param([string]$aktion = "liste", [string]$id = "")
$ErrorActionPreference = "Stop"
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Collections.Generic;

[ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class MMDeviceEnumeratorCom {}
[ComImport, Guid("870AF99C-171D-4F9E-AF0D-E63DF40C2BC9")] class PolicyConfigCom {}

[Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IMMDeviceEnumerator {
  int EnumAudioEndpoints(int dataFlow, int stateMask, out IMMDeviceCollection devices);
  int GetDefaultAudioEndpoint(int dataFlow, int role, out IMMDevice device);
}
[Guid("0BD7A1BE-7A1A-44DB-8397-CC5392387B5E"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IMMDeviceCollection {
  int GetCount(out int count);
  int Item(int index, out IMMDevice device);
}
[Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IMMDevice {
  int Activate(ref Guid iid, int ctx, IntPtr p, [MarshalAs(UnmanagedType.IUnknown)] out object o);
  int OpenPropertyStore(int access, out IPropertyStore store);
  int GetId([MarshalAs(UnmanagedType.LPWStr)] out string id);
}
[Guid("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IPropertyStore {
  int GetCount(out int c);
  int GetAt(int i, out PropertyKey k);
  int GetValue(ref PropertyKey k, out PropVariant v);
}
[StructLayout(LayoutKind.Sequential)] struct PropertyKey { public Guid fmtid; public int pid; }
[StructLayout(LayoutKind.Explicit)] struct PropVariant { [FieldOffset(0)] public short vt; [FieldOffset(8)] public IntPtr p; [FieldOffset(16)] public IntPtr p2; }

[Guid("f8679f50-850a-41cf-9c72-430f290290c8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IPolicyConfig {
  int GetMixFormat(); int GetDeviceFormat(); int ResetDeviceFormat(); int SetDeviceFormat();
  int GetProcessingPeriod(); int SetProcessingPeriod(); int GetShareMode(); int SetShareMode();
  int GetPropertyValue(); int SetPropertyValue();
  int SetDefaultEndpoint([MarshalAs(UnmanagedType.LPWStr)] string id, int role);
  int SetEndpointVisibility();
}

public static class PfAudio {
  static string Name(IMMDevice d) {
    IPropertyStore s; d.OpenPropertyStore(0, out s);
    var k = new PropertyKey { fmtid = new Guid("a45c254e-df1c-4efd-8020-67d146a850e0"), pid = 14 };
    PropVariant v; s.GetValue(ref k, out v);
    return v.vt == 31 ? Marshal.PtrToStringUni(v.p) : "";
  }
  public static string Liste() {
    var e = (IMMDeviceEnumerator)new MMDeviceEnumeratorCom();
    var teile = new List<string>();
    for (int flow = 0; flow < 2; flow++) {
      IMMDeviceCollection c; e.EnumAudioEndpoints(flow, 1, out c);
      int n; c.GetCount(out n);
      for (int i = 0; i < n; i++) {
        IMMDevice d; c.Item(i, out d); string id; d.GetId(out id);
        teile.Add("{\"art\":\"" + (flow == 0 ? "wiedergabe" : "aufnahme") + "\",\"id\":" + Js(id) + ",\"name\":" + Js(Name(d)) + "}");
      }
    }
    string std = "";
    for (int flow = 0; flow < 2; flow++) {
      IMMDevice d; string id = "";
      if (e.GetDefaultAudioEndpoint(flow, 0, out d) == 0) d.GetId(out id);
      std += (flow == 0 ? "\"std_wiedergabe\":" : ",\"std_aufnahme\":") + Js(id);
    }
    return "{\"geraete\":[" + string.Join(",", teile) + "]," + std + "}";
  }
  public static void Setze(string id) {
    var p = (IPolicyConfig)new PolicyConfigCom();
    for (int role = 0; role < 3; role++) Marshal.ThrowExceptionForHR(p.SetDefaultEndpoint(id, role));
  }
  static string Js(string s) {
    return "\"" + (s ?? "").Replace("\\", "\\\\").Replace("\"", "\\\"") + "\"";
  }
}
"@
if ($aktion -eq "liste") { [Console]::OutputEncoding = [Text.Encoding]::UTF8; [PfAudio]::Liste() }
elseif ($aktion -eq "setze" -and $id) { [PfAudio]::Setze($id); "ok" }
else { throw "unbekannte Aktion" }

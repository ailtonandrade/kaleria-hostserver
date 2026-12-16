// Abre o jogo (runtime\python + kaleria.py) sem janela preta.
// Com "--liberar" cria a permissao no firewall, so para a rede local. O Windows pede confirmacao antes.
// Com "--bloquear" desfaz. "--desinstalar" so pede a confirmacao se a permissao existir.
using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Kaleria HostServer")]
[assembly: AssemblyProduct("Kaleria HostServer")]
// A versao vem de nucleo.py, pelo montar.ps1

static class Programa
{
    const string Nome = "Kaleria HostServer";

    static string T(string pt, string en)
    {
        return System.Globalization.CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "pt" ? pt : en;
    }

    static int Netsh(string args)
    {
        string netsh = Path.Combine(Environment.SystemDirectory, "netsh.exe");
        var p = Process.Start(new ProcessStartInfo(netsh, "advfirewall firewall " + args) { UseShellExecute = false, CreateNoWindow = true });
        p.WaitForExit();
        return p.ExitCode;
    }

    static int Firewall(bool liberar)
    {
        Netsh("delete rule name=\"" + Nome + "\"");
        if (!liberar) return 0;
        string regra = "add rule name=\"" + Nome + "\" dir=in action=allow remoteip=192.168.0.0/16,10.0.0.0/8,172.16.0.0/12 profile=any ";
        int r = Netsh(regra + "protocol=TCP localport=7171,7172,8088,8450");   // jogo, entrada no mundo e celular
        return r != 0 ? r : Netsh(regra + "protocol=UDP localport=8089"); // lista de mundos dos amigos
    }

    [STAThread]
    static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--liberar") return Firewall(true);
        if (args.Length == 1 && args[0] == "--bloquear") return Firewall(false);

        if (args.Length == 1 && args[0] == "--desinstalar")
        {
            if (Netsh("show rule name=\"" + Nome + "\"") != 0) return 0;
            try
            {
                var p = Process.Start(new ProcessStartInfo(Application.ExecutablePath, "--bloquear") { UseShellExecute = true, Verb = "runas" });
                p.WaitForExit();
            }
            catch (Win32Exception) { } // a pessoa nao quis: a permissao fica
            return 0;
        }

        string pasta = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(pasta, "runtime", "python", "pythonw.exe");
        string jogo = Path.Combine(pasta, "kaleria.py");
        if (!File.Exists(python) || !File.Exists(jogo))
        {
            MessageBox.Show(T("Faltam arquivos do jogo.\n\nInstale de novo.", "Game files are missing.\n\nInstall it again."), Nome,
                            MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 1;
        }
        try
        {
            Process.Start(new ProcessStartInfo(python, "-I -X utf8 \"" + jogo + "\"") { UseShellExecute = false, WorkingDirectory = pasta });
            return 0;
        }
        catch (Win32Exception e)
        {
            MessageBox.Show(T("Não consegui abrir o jogo.\n\n", "Couldn't open the game.\n\n") + e.Message, Nome, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}

// Abre o jogo (runtime\python + tibia_hostserver.py) sem janela preta.
// Com "--liberar" cria a permissao no firewall, so para a rede local. O Windows pede confirmacao antes.
// Com "--bloquear" desfaz. "--desinstalar" so pede a confirmacao se a permissao existir.
using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Tibia HostServer")]
[assembly: AssemblyProduct("Tibia HostServer")]
[assembly: AssemblyVersion("0.1.0.0")]
[assembly: AssemblyFileVersion("0.1.0.0")]

static class Programa
{
    const string Nome = "Tibia HostServer";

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
        int r = Netsh(regra + "protocol=TCP localport=7171,7172,8088");   // jogo e entrada no mundo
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
        string jogo = Path.Combine(pasta, "tibia_hostserver.py");
        if (!File.Exists(python) || !File.Exists(jogo))
        {
            MessageBox.Show("Faltam arquivos do jogo.\n\nSe você abriu de dentro do .zip, extraia tudo primeiro.", Nome,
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
            MessageBox.Show("Não consegui abrir o jogo.\n\n" + e.Message, Nome, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}

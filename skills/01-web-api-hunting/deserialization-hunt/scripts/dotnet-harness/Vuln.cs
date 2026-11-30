using System;
using System.IO;
using System.Runtime.Serialization.Formatters.Binary;

class Vuln
{
    static void Main(string[] args)
    {
        if (args.Length != 1)
        {
            Console.Error.WriteLine("usage: vuln <payload.bin>");
            Environment.Exit(2);
        }
        var fmt = new BinaryFormatter();
        using (var s = File.OpenRead(args[0]))
        {
            object obj = fmt.Deserialize(s);
            Console.WriteLine("[harness] deserialized " + obj.GetType().FullName);
        }
    }
}

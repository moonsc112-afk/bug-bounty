using System;
using System.IO;
using System.Runtime.Serialization;

[Serializable]
public class Exploit
{
    [OnDeserialized]
    private void OnDeserialized(StreamingContext context)
    {
        File.WriteAllText("marker.txt", "pwned");
    }
}

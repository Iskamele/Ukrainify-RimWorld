// ildump <dll> <text or =Type.Method> ...: the IL of the methods that mention the text, or of the named method
using System; using System.Linq; using Mono.Cecil;
var m = ModuleDefinition.ReadModule(args[0]);
System.Collections.Generic.IEnumerable<TypeDefinition> All(TypeDefinition t) => new[]{t}.Concat(t.NestedTypes.SelectMany(All));
foreach (var t in m.Types.SelectMany(All)) foreach (var x in t.Methods.Where(x => x.HasBody)) {
  bool named = args.Skip(1).Any(a => a.StartsWith("=") && (t.Name + "." + x.Name) == a.Substring(1));
  bool refs = args.Skip(1).Any(a => !a.StartsWith("=") && x.Body.Instructions.Any(i => i.Operand != null && i.Operand.ToString().Contains(a)));
  if (named || refs) { Console.WriteLine("## " + x.FullName); foreach (var i in x.Body.Instructions) Console.WriteLine("  " + i.OpCode + " " + i.Operand); } }

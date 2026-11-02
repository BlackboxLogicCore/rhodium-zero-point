import com.sun.source.util.JavacTask;
import javax.tools.*;
import java.util.List;
/** Syntax parsing only; deliberately does not claim Android API linkage/build. */
class ParseAndroidSource {
  public static void main(String[] args)throws Exception{
    JavaCompiler compiler=ToolProvider.getSystemJavaCompiler();
    DiagnosticCollector<JavaFileObject> diagnostics=new DiagnosticCollector<>();
    try(StandardJavaFileManager files=compiler.getStandardFileManager(diagnostics,null,null)){
      JavacTask task=(JavacTask)compiler.getTask(null,files,diagnostics,List.of("-proc:none"),null,files.getJavaFileObjects(args));
      task.parse();
      for(Diagnostic<?> d:diagnostics.getDiagnostics())if(d.getKind()==Diagnostic.Kind.ERROR)throw new AssertionError(d.toString());
      System.out.println("PASS_JAVA_SYNTAX_ONLY_NOT_ANDROID_BUILD");
    }
  }
}

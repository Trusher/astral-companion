// Synthetic WebView2 fixture for measure.py. Only this HWND is a valid target.
// Measures the time from requesting a DOM change until Guard reports the new
// panel geometry. It does not start ChatGPT or time the composited overlay.
using System;
using System.Drawing;
using System.IO;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using System.Windows.Automation;

namespace Astral {
static class Native {
  internal static IntPtr sample;
  public struct Rect { public int l,t,r,b; public Rectangle Area {get{return Rectangle.FromLTRB(l,t,r,b);}} }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h,out Rect r);
  [DllImport("user32.dll")] public static extern uint GetDpiForWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr h);
  internal static bool Chat(IntPtr h){return h==sample;}
  internal static IntPtr GetForegroundWindow(){return sample;}
  internal static IntPtr GetAncestor(IntPtr h,int t){return sample;}
  internal static IntPtr WindowFromPoint(Point p){throw new Exception("unexpected hit test");}
}
class PanelSwitch : Form {
  WebView2 view=new WebView2();
  readonly Guard guard=new Guard();
  readonly Timer watch=new Timer{Interval=32},tick=new Timer{Interval=100};
  Clearance now;
  bool done;
  [STAThread] static void Main(){
    Native.SetProcessDpiAwarenessContext(new IntPtr(-4));
    Application.Run(new PanelSwitch());
  }
  protected override bool ShowWithoutActivation {get{return true;}}
  public PanelSwitch(){
    AutoScaleMode=AutoScaleMode.None;FormBorderStyle=FormBorderStyle.None;ShowInTaskbar=false;
    StartPosition=FormStartPosition.Manual;Bounds=new Rectangle(-15000,0,2560,1380);
    view.Dock=DockStyle.Fill;Controls.Add(view);
    Shown+=async delegate{
      try{await Test();Log("PASS");}
      catch(Exception e){Environment.ExitCode=1;Console.Error.WriteLine("FAIL "+e);}
      done=true;tick.Stop();watch.Stop();guard.Completed=null;guard.Pause();Close();
    };
  }
  static void Log(string s){Console.WriteLine(s);}
  void Track(){
    if(done)return;
    now=guard.Read(Handle,Rectangle.Empty,true);
#if V45
    watch.Interval=guard.PanelInterval;
#endif
    watch.Enabled=guard.WatchingCard;
  }
  async Task Test(){
    Native.sample=Handle;
    var options=new CoreWebView2EnvironmentOptions("--disable-background-networking --disable-component-update --no-first-run --force-renderer-accessibility");
    var env=await CoreWebView2Environment.CreateAsync(null,Path.GetFullPath("webview-profile"),options);
    await view.EnsureCoreWebView2Async(env);
    var core=view.CoreWebView2;
    core.NavigateToString(@"<!DOCTYPE html><html><style>body{margin:0}input{position:absolute;bottom:20px;left:20%;height:48px;width:25%}#doc{position:absolute;top:82px;right:0;width:50%;bottom:0}#card{position:absolute;top:86px;right:10px;width:300px;padding:10px 0}#card div{height:185px}</style>
    <input id='edit'><main id='root'></main>
    <script>function change(wide){document.getElementById('edit').style.width=wide?'25%':'55%';document.getElementById('root').innerHTML=wide?
     '<div role=group aria-label=preview id=doc>doc</div>':
     '<div id=card><div role=group aria-label=one>row1</div><div role=group aria-label=two>row2</div></div>'; return document.getElementById(wide?'doc':'card').getBoundingClientRect().width}
     change(true);</script></html>");
    await Task.Delay(900);
    Log("form "+Bounds+" dpi="+Native.GetDpiForWindow(Handle));
    IntPtr h=Handle;
    guard.Completed=Track;
    watch.Tick+=async delegate{if(await guard.PollCard(h))Track();};
    tick.Tick+=delegate{Track();};tick.Start();Track();
    await Task.Delay(1050);
    Log("initial "+(now==null?"null":now.panel+" document="+now.document+" edit="+now.editor+" watching="+guard.WatchingCard));
    if(now==null||!now.document){
      await Task.Run(()=>Dump(h));throw new Exception("initial state");
    }
    for(int i=0;i<16;i++){
      bool wide=i%2==1;
      await Task.Delay(93+(i*17)%57);
      var sw=Stopwatch.StartNew();
      var s=await core.ExecuteScriptAsync("change("+(wide?"true":"false")+")");
      while(now==null||now.panel.IsEmpty||now.document!=wide||(wide?now.panel.Width<1000:now.panel.Width>=550)){
        if(sw.ElapsedMilliseconds>2300){
          Log("timeout "+s+" "+(now==null?"null":now.panel+" document="+now.document+" edit="+now.editor+" watching="+guard.WatchingCard));
          await Task.Run(()=>Dump(h));throw new Exception("transition");
        }
        await Task.Delay(3);
      }
      Log((wide?"expand ":"shrink ")+sw.ElapsedMilliseconds+" ms "+now.panel+" document="+now.document+" watching="+guard.WatchingCard);
    }
  }
  void Dump(IntPtr h){
    using(Clearance.Query(true).Activate()){
      foreach(AutomationElement e in AutomationElement.FromHandle(h).FindAll(TreeScope.Descendants,Condition.TrueCondition))
        Log(e.Cached.ControlType.ProgrammaticName+" "+e.Cached.BoundingRectangle);
    }
  }
}
}

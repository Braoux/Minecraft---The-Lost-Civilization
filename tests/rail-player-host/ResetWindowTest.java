package fr.tlc.playlab;

public final class ResetWindowTest {
    private static int checks;
    private static void must(boolean c){checks++;if(!c)throw new AssertionError("case "+checks);}
    public static void main(String[] args) {
        must(ResetWindow.canStart(21,true,true));
        must(!ResetWindow.canStart(20,true,true));
        must(!ResetWindow.canStart(21,false,true));
        must(!ResetWindow.canStart(21,true,false));
        var w=new ResetWindow(100);
        must(w.observe(100,false,true)==ResetWindow.Result.PENDING);
        must(w.observe(101,true,true)==ResetWindow.Result.PENDING);
        must(w.observe(102,true,true)==ResetWindow.Result.COMPLETE);
        must(w.observe(103,true,true)==ResetWindow.Result.REFUSED);
        w=new ResetWindow(100);must(w.observe(102,true,true)==ResetWindow.Result.REFUSED);
        must(w.observe(101,true,true)==ResetWindow.Result.REFUSED);
        w=new ResetWindow(100);must(w.observe(101,false,true)==ResetWindow.Result.REFUSED);
        w=new ResetWindow(100);must(w.observe(101,true,false)==ResetWindow.Result.REFUSED);
        w=new ResetWindow(100);must(w.observe(99,true,true)==ResetWindow.Result.REFUSED);
        w=new ResetWindow(100);must(w.observe(101,true,true)==ResetWindow.Result.PENDING);
        must(w.observe(101,true,true)==ResetWindow.Result.REFUSED);
        w=new ResetWindow(100);must(w.observe(101,true,true)==ResetWindow.Result.PENDING);
        must(w.observe(102,true,false)==ResetWindow.Result.REFUSED);
        boolean invalid=false;try{new ResetWindow(Long.MAX_VALUE);}catch(IllegalArgumentException ex){invalid=true;}
        must(invalid);System.out.println("TLC_RAIL_RESET_WINDOW_PASS checks="+checks);
    }
}

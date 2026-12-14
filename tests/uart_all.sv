// 50 MHz, independent host bit timing rounded to nearest nanosecond.
`timescale 1ns/1ps
module uart_all;
    reg clk=0,rx=1,key_n=1;
    wire tx;
    wire [7:0] seg;
    wire [5:0] sel;
    top dut(clk,key_n,rx,tx,seg,sel);
    always #10 clk=~clk;
    integer fd,logfile,n,i,k,count=0,expected,label;
    reg [7:0] frame [0:96];
    reg [7:0] reply;
    time t0,t1,t2;
    task send(input [7:0] x);
        integer b;
        begin
            rx=0; #8681;
            for(b=0;b<8;b=b+1) begin rx=x[b]; #8681; end
            rx=1; #8681;
        end
    endtask
    initial begin
        #1000;
        fd=$fopen("tests/test_frames.txt","r");
        logfile=$fopen("results/rtl_wire.csv","w");
        if(!fd || !logfile) $fatal(1,"Open failed");
        $fdisplay(logfile,"row,bytes_with_lf,label,int8,actual,decision_ns,reply_ns");
        while ($fscanf(fd,"%d",n)==1) begin
            for(i=0;i<n;i=i+1)
                if($fscanf(fd,"%d",frame[i])!=1) $fatal(1,"Truncated input");
            if($fscanf(fd,"%d %d",expected,label)!=2) $fatal(1,"Missing label");
            t0=$time;
            fork
                for(i=0;i<n;i=i+1) send(frame[i]);
                begin
                    @(posedge dut.done);
                    t1=$time;
                    @(negedge tx);
                    #13021;
                    for(k=0;k<8;k=k+1) begin reply[k]=tx; #8681; end
                    if(tx!==1 || reply!==48+expected || dut.digit!==expected)
                        $fatal(1,"row %d mismatch",count);
                    #4340;
                    t2=$time;
                end
            join
            $fdisplay(logfile,"%0d,%0d,%0d,%0d,%0d,%0d,%0d",count,n,label,expected,reply-48,t1-t0,t2-t0);
            count=count+1;
            #1000;
        end
        if(count!=395) $fatal(1,"row count");
        $fclose(logfile);
        $display("PASS UART: 395/395 replies match INT8");
        $finish;
    end
    initial #2000000000 $fatal(1,"timeout");
endmodule

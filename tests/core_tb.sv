module core_tb;
    reg clk=0, reset=1, valid=0, bad=0;
    reg [7:0] data;
    wire [3:0] digit;
    wire done;
    classifier dut(clk,reset,data,valid,bad,digit,done);
    always #1 clk=~clk;
    integer fd, n, i, j, expected, score, testcount=0;
    task send(input [7:0] x);
        begin
            @(negedge clk); data=x; valid=1;
            @(negedge clk); valid=0;
            repeat(3) @(negedge clk);
        end
    endtask
    initial begin
        repeat(3) @(negedge clk);
        reset=0;
        fd=$fopen("tests/input.txt","r");
        if(!fd) $fatal(1,"No vectors");
        while ($fscanf(fd,"%d",n)==1) begin
            for(i=0;i<n;i=i+1) begin
                if($fscanf(fd,"%d",j)!=1) $fatal(1,"bad byte");
                send(j);
            end
            if($fscanf(fd,"%d",expected)!=1) $fatal(1,"bad label");
            for(i=0;i<10;i=i+1) begin
                if($fscanf(fd,"%d",score)!=1) $fatal(1,"bad score");
                if(dut.acc[i]!==score) $fatal(1,"row %d index %d actual %d expected %d",testcount,i,dut.acc[i],score);
            end
            repeat(9) @(negedge clk);
            if(!done || digit!==expected) $fatal(1,"bad result %d at row %d",digit,testcount);
            testcount=testcount+1;
        end
        if(testcount<2700) $fatal(1,"too few vectors");
        for(i=0;i<97;i=i+1) send(49);
        send(10);
        if(digit!==0) $fatal(1,"overflow not rejected");
        send(57); bad=1; @(negedge clk); bad=0; send(10);
        if(digit!==0) $fatal(1,"bad frame not rejected");
        send(57); send(13); send(10); repeat(9) @(negedge clk);
        if(digit!==9) $fatal(1,"recovery");
        $display("PASS core: %0d rows, all logits and decisions, overflow, error, CRLF",testcount);
        $finish;
    end
endmodule

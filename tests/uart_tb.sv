module uart_tb;
    reg clk=0,rx=1,key_n=1;
    wire tx;
    wire [7:0] seg;
    wire [5:0] sel;
    top dut(clk,key_n,rx,tx,seg,sel);
    always #10 clk=~clk;
    task send_byte(input [7:0] x);
        integer i;
        begin
            rx=0; #8681;
            for(i=0;i<8;i=i+1) begin rx=x[i]; #8681; end
            rx=1; #8681;
        end
    endtask
    task check_packet(input string s, input integer expect_digit, input [7:0] pattern);
        integer j,k;
        reg [7:0] result;
        reg [5:0] active, seen;
        begin
            fork
                begin
                    for(j=0;j<s.len();j=j+1) send_byte(s[j]);
                    send_byte(10);
                end
                begin
                    @(negedge tx);
                    #13021;
                    for(k=0;k<8;k=k+1) begin result[k]=tx; #8681; end
                    if(tx!==1 || result!==48+expect_digit || seg!==pattern)
                        $fatal(1,"ACK or display mismatch: %d %h",result,seg);
                end
            join
            seen=0;
            repeat(50000) begin
                @(negedge clk);
                active=~sel;
                if((active & (active-1))!=0) $fatal(1,"overlap");
                seen=seen | active;
            end
            if(seen!==(expect_digit ? 6'h3f:6'h00)) $fatal(1,"scan failed");
        end
    endtask
    initial begin
        #1000;
        check_packet("1",1,8'h60);
        check_packet("2",2,8'hda);
        check_packet("3",3,8'hf2);
        check_packet("4",4,8'h66);
        check_packet("5",5,8'hb6);
        check_packet("6",6,8'hbe);
        check_packet("7",7,8'he0);
        check_packet("8",8,8'hfe);
        check_packet("9",9,8'hf6);
        check_packet({8'hf1,8'he5,8'hec,8'hfc},7,8'he0); // семь
        check_packet("",0,0);
        $display("PASS UART 115200, 1..9, CP1251, blank, scan of all six positions");
        $finish;
    end
    initial #30000000 $fatal(1,"UART timeout");
endmodule

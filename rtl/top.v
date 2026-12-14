module top #(parameter DIV=434)(
    input wire clk, key_n, rx,
    output wire tx, output reg [7:0] seg, output wire [5:0] sel_n
);
    reg [3:0] startup = 0;
    always @(posedge clk) startup <= {startup[2:0],key_n};
    wire reset = !startup[3];
    wire [7:0] data;
    wire valid, bad, done;
    wire [3:0] digit;
    uart_rx #(.DIV(DIV)) receiver(clk,reset,rx,data,valid,bad);
    classifier model(clk,reset,data,valid,bad,digit,done);
    uart_tx #(.DIV(DIV)) sender(clk,reset,done,{4'h3,digit},tx);

    // One active digit at a time; a blank interval avoids overlap.
    reg [12:0] tick;
    reg [5:0] select;
    always @(posedge clk) begin
        if(reset) begin
            select <= 6'b000001;
            tick <= 0;
        end else begin
            tick <= tick+1'b1;
            if(tick==8191) select <= {select[4:0],select[5]};
        end
    end
    assign sel_n = (reset || digit==0 || tick<16) ? 6'b111111 : ~select;
    // seg[7:0] = a,b,c,d,e,f,g,dp. High turns on a segment.
    always @* begin
        case(digit)
            1: seg=8'h60;
            2: seg=8'hda;
            3: seg=8'hf2;
            4: seg=8'h66;
            5: seg=8'hb6;
            6: seg=8'hbe;
            7: seg=8'he0;
            8: seg=8'hfe;
            9: seg=8'hf6;
            default: seg=0;
        endcase
    end
endmodule

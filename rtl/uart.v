// 115200 baud, 8N1, 50 MHz. Two flip-flops synchronize the asynchronous RX pin.
module uart_rx #(parameter DIV=434)(
    input wire clk, reset, rx,
    output reg [7:0] data, output reg valid, output reg frame_error
);
    reg meta,sync;
    reg [9:0] timer;
    reg [3:0] step;
    always @(posedge clk) begin
        meta <= rx;
        sync <= meta;
        valid <= 0;
        frame_error <= 0;
        if(reset) begin
            step <= 0;
            meta <= 1;
            sync <= 1;
        end else if(step==0) begin
            if(!sync) begin
                step <= 1;
                timer <= DIV/2-1;
            end
        end else if(timer!=0) timer <= timer-1'b1;
        else begin
            timer <= DIV-1;
            step <= step+1'b1;
            if(step==1) begin
                if(sync) step <= 0;
            end else if(step<=9) data <= {sync,data[7:1]};
            else begin
                valid <= sync;
                frame_error <= !sync;
                step <= 0;
            end
        end
    end
endmodule

module uart_tx #(parameter DIV=434)(
    input wire clk, reset, start, input wire [7:0] data,
    output wire tx
);
    reg [9:0] bits,timer;
    reg [3:0] remain;
    assign tx = bits[0];
    always @(posedge clk) begin
        if(reset) begin
            bits <= 10'h3ff;
            remain <= 0;
        end else if(remain==0) begin
            if(start) begin
                bits <= {1'b1,data,1'b0};
                remain <= 10;
                timer <= DIV-1;
            end
        end else if(timer==0) begin
            bits <= {1'b1,bits[9:1]};
            remain <= remain-1'b1;
            timer <= DIV-1;
        end else timer <= timer-1'b1;
    end
endmodule

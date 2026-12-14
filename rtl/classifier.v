// One CP1251 byte at a time. LF commits a prediction. The input source
// leaves >= 20 clocks between bytes (UART provides 4340 at 50 MHz).
module classifier(
    input wire clk, input wire reset,
    input wire [7:0] data, input wire valid, input wire frame_error,
    output reg [3:0] digit, output reg done
);
    reg [7:0] a,b;
    reg [6:0] count;
    reg discard;
    reg [10:0] addr;
    reg [79:0] rom [0:2047];
    reg [79:0] word;
    initial $readmemh("rtl/weights.hex",rom);
    always @(posedge clk) word <= rom[addr];

    // These are shift/add constants; only the lowest 11 bits matter.
    wire eol = data == 8'd10;
    wire [10:0] c = (eol || data==32) ? 11'd0 : {3'b0,data};
    wire [10:0] aa = {3'b0,a};
    wire [10:0] bb = {3'b0,b};
    wire [10:0] hash = (aa<<9)+(aa<<3)+aa+(bb<<6)+(bb<<1)+bb+(c<<3)+(c<<2)+c;
    reg signed [15:0] acc [0:9];
    reg signed [15:0] best;
    reg [3:0] winner,idx;
    reg [1:0] state;
    reg last;
    localparam READ=0, WAIT_ROM=1, ADD=2, MAX=3;
    integer i;
    always @(posedge clk) begin
        done <= 0;
        if(reset) begin
            digit <= 0;
            state <= READ;
            a <= 0;
            b <= 0;
            discard <= 0;
            count <= 0;
            for(i=0;i<10;i=i+1) acc[i] <= 0;
        end else begin
            if(frame_error) discard <= 1;
            case(state)
            READ: if(valid && data!=13) begin
                if(eol && (discard || count==0)) begin
                    digit <= 0;
                    done <= 1;
                    a <= 0;
                    b <= 0;
                    count <= 0;
                    discard <= 0;
                    for(i=0;i<10;i=i+1) acc[i] <= 0;
                end else if(discard || (count==96 && !eol)) discard <= 1;
                else begin
                    addr <= hash;
                    last <= eol;
                    a <= (c==0) ? 0 : b;
                    b <= c[7:0];
                    count <= count+1'b1;
                    state <= WAIT_ROM;
                end
            end
            WAIT_ROM: state <= ADD;
            ADD: begin
                for(i=0;i<10;i=i+1)
                    acc[i] <= acc[i]+$signed(word[i*8+:8]);
                state <= last ? MAX : READ;
                idx <= 0;
                best <= 16'sh8000;
                winner <= 0;
            end
            MAX: begin
                if(acc[idx] > best) begin
                    best <= acc[idx];
                    winner <= idx;
                end
                idx <= idx+1'b1;
                if(idx==9) begin
                    digit <= (acc[9] > best) ? 4'd9 : winner;
                    done <= 1;
                    state <= READ;
                    count <= 0;
                    for(i=0;i<10;i=i+1) acc[i] <= 0;
                end
            end
            endcase
        end
    end
endmodule

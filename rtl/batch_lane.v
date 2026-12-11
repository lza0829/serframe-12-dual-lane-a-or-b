// 合装钩：多套成帧合跑时挂接；透传套名计数，并交出采纳线身份
// pack_bad 时收回身份（2'b00），通关不得偷偷亮绿
module batch_lane (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [3:0] pack_id,
    input  wire       pack_bad,
    input  wire [1:0] line_sel,
    output reg  [3:0] accepted_id,
    output reg        reject,
    output reg  [1:0] adopted_line
);
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            accepted_id <= 4'd0;
            reject      <= 1'b0;
            adopted_line <= 2'b00;
        end else begin
            reject      <= pack_bad;
            accepted_id <= pack_bad ? 4'd0 : pack_id;
            adopted_line <= pack_bad ? 2'b00 : line_sel;
        end
    end
endmodule

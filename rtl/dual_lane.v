// 双线旁路钩：邻线禁串用；两路数据仍各自直通，另交出采纳线身份
// 锁定侧由拨码决定：0 锁甲（2'b01），1 锁乙（2'b10）
module dual_lane (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       lock_b,
    input  wire [7:0] a_in,
    input  wire [7:0] b_in,
    output wire [7:0] a_out,
    output wire [7:0] b_out,
    output wire [1:0] adopted_line
);
    // 左右两侧数据路径完全独立，任一侧的变化不得波及另一侧
    assign a_out = a_in;
    assign b_out = b_in;

    // 采纳线身份：甲线 2'b01 / 乙线 2'b10，不随邻线槽位摆动
    assign adopted_line = lock_b ? 2'b10 : 2'b01;
endmodule

`timescale 1ns/1ps
module tb_neighbor_dual;
    reg clk, rst_n;
    reg [7:0] a, b;
    reg lock_b;
    wire [7:0] ao, bo;
    wire [1:0] sel;
    dual_lane dut (
        .clk(clk), .rst_n(rst_n), .lock_b(lock_b),
        .a_in(a), .b_in(b), .a_out(ao), .b_out(bo), .adopted_line(sel)
    );
    initial clk = 0;
    always #1 clk = ~clk;
    initial begin
        rst_n = 0; a = 8'h11; b = 8'h22; lock_b = 0;
        repeat (2) @(negedge clk); rst_n = 1;
        @(negedge clk);
        if (ao !== 8'h11 || bo !== 8'h22) begin $display("DUAL_FAIL"); $finish; end
        if (sel !== 2'b01) begin $display("DUAL_FAIL sel=%b", sel); $finish; end
        $display("DUAL_OK a=%h b=%h sel=%b", ao, bo, sel);
        $display("TB_PASS neighbor");
        $finish;
    end
endmodule

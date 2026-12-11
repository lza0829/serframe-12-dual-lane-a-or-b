`timescale 1ns/1ps
// 双线波形仿真门：锁定侧身份、邻线禁串、合装坏套不亮绿
module tb_dual_books;
    reg clk, rst_n;
    reg [7:0] a_in, b_in;
    reg lock_b;
    wire [7:0] a_out, b_out;
    wire [1:0] dual_sel;

    reg [3:0] pack_id;
    reg pack_bad;
    wire [3:0] accepted_id;
    wire reject;
    wire [1:0] batch_sel;

    dual_lane u_dual (
        .clk(clk), .rst_n(rst_n), .lock_b(lock_b),
        .a_in(a_in), .b_in(b_in),
        .a_out(a_out), .b_out(b_out),
        .adopted_line(dual_sel)
    );

    batch_lane u_batch (
        .clk(clk), .rst_n(rst_n), .pack_id(pack_id), .pack_bad(pack_bad),
        .line_sel(dual_sel),
        .accepted_id(accepted_id), .reject(reject),
        .adopted_line(batch_sel)
    );

    initial clk = 0;
    always #1 clk = ~clk;

    integer fails;
    task check;
        input cond;
        input [255:0] tag;
        begin
            if (!cond) begin
                fails = fails + 1;
                $display("DUAL_FAIL %0s", tag);
            end
        end
    endtask

    initial begin
        fails = 0;
        rst_n = 0; a_in = 8'h11; b_in = 8'h22;
        lock_b = 0; pack_id = 4'd1; pack_bad = 0;
        repeat (2) @(negedge clk);
        rst_n = 1;
        @(negedge clk);

        // 邻线禁串：两侧数据各自直通
        check(a_out === 8'h11, "a_passthrough");
        check(b_out === 8'h22, "b_passthrough");
        // 锁甲：采纳线身份 = 甲（2'b01）
        check(dual_sel === 2'b01, "adopt_a");
        @(negedge clk);
        check(batch_sel === 2'b01, "batch_adopt_a");

        // 一侧变化不得波及另一侧
        a_in = 8'h5A;
        @(negedge clk);
        check(a_out === 8'h5A, "a_isolated_change");
        check(b_out === 8'h22, "b_not_killed_by_a");
        b_in = 8'hC3;
        @(negedge clk);
        check(a_out === 8'h5A, "a_not_killed_by_b");
        check(b_out === 8'hC3, "b_isolated_change");

        // 拨到锁乙：身份整套换边
        lock_b = 1;
        @(negedge clk);
        check(dual_sel === 2'b10, "adopt_b");
        check(batch_sel === 2'b10, "batch_adopt_b");

        // 坏套：身份收回，通关不得亮绿
        pack_bad = 1;
        @(negedge clk);
        @(negedge clk);
        check(reject === 1'b1, "bad_reject");
        check(accepted_id === 4'd0, "bad_accepted_zero");
        check(batch_sel === 2'b00, "bad_no_green");

        // 好套：身份恢复
        pack_bad = 0;
        @(negedge clk);
        @(negedge clk);
        check(reject === 1'b0, "good_accept");
        check(batch_sel === 2'b10, "good_restores_identity");

        if (fails != 0) begin
            $display("DUAL_BOOKS_FAIL fails=%0d", fails);
            $finish;
        end
        $display("DUAL_BOOKS_OK");
        $display("TB_PASS dual_books");
        $finish;
    end
endmodule

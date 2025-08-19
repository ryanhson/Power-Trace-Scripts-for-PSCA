`timescale 1ns/1ps

module aes_layout_tb;
  // Inputs to the synthesized AES design (regs for driving inputs)
  reg         resetn;
  reg         clock;
  reg         enc_dec;   // 0: Encrypt, 1: Decrypt.
  reg         key_exp;   // Key expansion trigger.
  reg         start;     // Start signal for encryption/decryption.
  reg  [127:0] key_in;   // 128-bit key input.
  reg  [127:0] text_in;  // 128-bit text input (plaintext for encryption).

  // Outputs from the AES design (wires to capture outputs)
  wire        key_val;
  wire        text_val;
  wire [127:0] text_out;
  wire [127:0] r10_key;
  wire        busy;

  // Instantiate the synthesized AES design (gate-level netlist)
  aes uut (
    .resetn   (resetn),
    .clock    (clock),
    .enc_dec  (enc_dec),
    .key_exp  (key_exp),
    .start    (start),
    .key_in   (key_in),
    .text_in  (text_in),
    .key_val  (key_val),
    .text_val (text_val),
    .text_out (text_out),
    .r10_key  (r10_key),
    .busy     (busy)
  );

  // Clock generation: 10 ns period (100 MHz)
  initial begin
    clock = 0;
    forever #5 clock = ~clock;
  end

  // Main stimulus
  initial begin
    $dumpfile("aes_layout_sim.vcd");
    $dumpvars(0, aes_layout_tb.uut);  // Dump all signals under the 'uut' (aes) instance
    // ^ Changed to focus on the design hierarchy

    // Initialize inputs
    resetn  = 0;
    enc_dec = 0;    // Encryption mode
    key_exp = 0;
    start   = 0;
    key_in  = 128'h2b7e151628aed2a6abf7158809cf4f3c;
    text_in = 128'h3243f6a8885a308d313198a2e0370734;

    // Apply reset for 20 ns
    #20;
    resetn = 1;
    // Wait a few cycles after reset
    #20;

    // Trigger key expansion
    key_exp = 1;
    #20;
    key_exp = 0;
    // Wait a few cycles for key expansion
    #20;

    // Start encryption
    start = 1;
    #10;
    start = 0;

    // Wait until encryption done
    wait (text_val == 1);
    #10;
    $display("Simulation complete: text_val is high. text_out = %h", text_out);
    $finish;
  end

endmodule

;; The assessment HTML embeds this module to run from file:// as well as Pages.
;; Inputs: consecutive Float64 arrays of rubric weights and passed-test weights.
(module
  (memory (export "memory") 1)
  (func $sum (param $start i32) (param $end i32) (result f64)
    (local $sum f64)
    (block $done
      (loop $next
        (br_if $done (i32.ge_u (local.get $start) (local.get $end)))
        (local.set $sum (f64.add (local.get $sum) (f64.load (local.get $start))))
        (local.set $start (i32.add (local.get $start) (i32.const 8)))
        (br $next)))
    (local.get $sum))
  (func (export "percentage") (param $split i32) (param $end i32) (result f64)
    (local $total f64)
    (local.set $total (call $sum (i32.const 0) (local.get $split)))
    (if (f64.eq (local.get $total) (f64.const 0))
      (then (local.set $total (f64.const 1))))
    (f64.div (f64.mul (f64.const 100) (call $sum (local.get $split) (local.get $end)))
             (local.get $total))))

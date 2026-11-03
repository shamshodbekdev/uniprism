import { useEffect, useState } from "react";
import { useSpring, useTransform, motion } from "framer-motion";

interface NumberCounterProps {
  value: number;
  duration?: number;
  className?: string;
  prefix?: string;
  suffix?: string;
}

export function NumberCounter({
  value,
  duration = 1,
  className = "",
  prefix = "",
  suffix = "",
}: NumberCounterProps) {
  const spring = useSpring(value, { duration: duration * 1000 });
  const display = useTransform(spring, (v) => Math.round(v).toLocaleString());
  const [displayValue, setDisplayValue] = useState("0");

  useEffect(() => {
    spring.set(value);
  }, [spring, value]);

  useEffect(() => {
    const unsubscribe = display.on("change", (v) => setDisplayValue(v));
    return () => unsubscribe();
  }, [display]);

  return (
    <motion.span className={className}>
      {prefix}
      {displayValue}
      {suffix}
    </motion.span>
  );
}
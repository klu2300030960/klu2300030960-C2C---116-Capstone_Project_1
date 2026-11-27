export const levels = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'] as const;
export type Level = typeof levels[number];
export interface Inputs {
  handshake_gap: number;
  tx_rate: number;
  rx_rate: number;
  packet_rate: number;
  anomaly: boolean;
}
export function calculate(v: Inputs) {
  const handshake = Math.min(v.handshake_gap / 900, 1) * 40;
  const traffic = Math.min((v.tx_rate + v.rx_rate) / 16000, 1) * 35;
  const packets = Math.min(v.packet_rate / 1500, 1) * 25;
  const base = Math.max(0, Math.min(100, Math.trunc(handshake + traffic + packets)));
  const score = Math.max(base, v.anomaly ? 75 : 0);
  const level: Level = score >= 90 ? 'CRITICAL' : score >= 70 ? 'HIGH' : score >= 40 ? 'MEDIUM' : 'LOW';
  return {handshake, traffic, packets, base, score, level};
}

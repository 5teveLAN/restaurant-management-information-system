import { useState, type FormEvent } from 'react';
import { payCash, startCheckout, type Order } from './api.ts';

/** E16 協助顧客結帳（本批：現金） */
export default function CheckoutPage({ employeeId }: { employeeId: string }) {
  const [orderId, setOrderId] = useState('');
  const [checkout, setCheckout] = useState<{ checkoutId: string; order: Order; amountDue: string } | null>(null);
  const [received, setReceived] = useState('');
  const [receipt, setReceipt] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  async function run(work: () => Promise<void>) {
    setBusy(true);
    setMessage('');
    try {
      await work();
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function search(event: FormEvent) {
    event.preventDefault();
    setCheckout(null);
    setReceipt('');
    setReceived('');
    run(async () => setCheckout(await startCheckout(employeeId, orderId.trim())));
  }

  function pay(event: FormEvent) {
    event.preventDefault();
    run(async () => {
      const result = await payCash(employeeId, checkout!.checkoutId, received);
      setCheckout(null);
      setOrderId('');
      setReceipt(result.receipt.text);
      setMessage(`結帳完成，找零 ${result.change}`);
    });
  }

  return (
    <section>
      <h2>結帳</h2>
      <form onSubmit={search}>
        <label>
          訂單編號 <input value={orderId} onChange={(e) => setOrderId(e.target.value)} required />
        </label>
        <button disabled={busy}>查詢訂單</button>
      </form>
      {message && <p role="status">{message}</p>}

      {checkout && (
        <>
          <h3>
            訂單 {checkout.order.orderId}（{checkout.order.tableNumber} 桌）
          </h3>
          <ul>
            {checkout.order.lines.map((line, index) => (
              <li key={index}>
                {line.name} x{line.quantity}：{line.amount}
              </li>
            ))}
          </ul>
          <p>應付金額：{checkout.amountDue}</p>
          <form onSubmit={pay}>
            <label>
              實收現金{' '}
              <input type="number" min={0} step="0.01" value={received} onChange={(e) => setReceived(e.target.value)} required />
            </label>
            <button disabled={busy}>確認付款</button>
          </form>
        </>
      )}

      {receipt && (
        <>
          <pre className="printable">{receipt}</pre>
          <button onClick={() => window.print()}>列印收據</button>
        </>
      )}
    </section>
  );
}

import PaymentResultLayout from "./PaymentResultLayout.jsx";

export default function FailurePage() {
  return (
    <PaymentResultLayout
      tone="failure"
      icon="✕"
      title="Pagamento não aprovado"
      description="O pagamento foi recusado ou cancelado e nada foi cobrado. Você pode voltar à loja e tentar de novo, com Pix ou outro cartão."
    />
  );
}

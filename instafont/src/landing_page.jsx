import { useState } from "react";
import BuyModal from "./buybodal";
import PlatformTabs from "./components/PlatformTabs.jsx";
import PlatformIcon from "./components/PlatformIcon.jsx";
import { PLATFORMS } from "./data/platforms.js";

const BENEFITS = [
  { icon: "🤝", title: "Mais Credibilidade", text: "Usuários e marcas confiam mais em perfis que já possuem uma base sólida de seguidores." },
  { icon: "🔒", title: "100% Seguro", text: "Não precisamos da sua senha. O processo usa apenas o seu @ ou o link público do perfil." },
  { icon: "♻️", title: "Reposição Garantida", text: "Reposição automática caso haja quedas na contagem do seu perfil." },
];

const TESTIMONIALS = [
  {
    initials: "MA",
    name: "Mariana Almeida",
    handle: "@use_mariclothes",
    platform: "instagram",
    text: "Criei uma loja de roupas e ninguém comprava por falta de confiança. Coloquei o pacote intermediário de seguidores e na mesma semana as vendas começaram a decolar.",
  },
  {
    initials: "RS",
    name: "Rodrigo Santos",
    handle: "@rodrigo.mkt",
    platform: "instagram",
    text: "Entrega absurdamente rápida. Fiquei com medo de cair de uma vez, mas já faz 3 semanas e os números continuam estáveis. Excelente atendimento no suporte.",
  },
  {
    initials: "GC",
    name: "Gabriela Costa",
    handle: "@gabicosta_beauty",
    platform: "instagram",
    text: "Como influenciadora de beleza, as marcas nem respondiam meus e-mails. Depois que mudei o patamar do meu perfil com o plano Influenciador, fechei parcerias!",
  },
];

const FAQ = [
  { q: "Vocês precisam da minha senha?", a: "Nunca. Precisamos apenas do seu nome de usuário (@) ou do link público do perfil para realizar o envio com segurança." },
  { q: "Em quanto tempo recebo?", a: "A entrega começa em minutos após a confirmação do pagamento e é feita de forma gradual para parecer natural." },
  { q: "Quais redes vocês atendem?", a: "Instagram já está disponível. YouTube, TikTok e LinkedIn estão chegando — os planos aparecem na aba de cada rede." },
  { q: "Quais formas de pagamento?", a: "Pix e cartão de crédito, processados com segurança pelo Mercado Pago." },
];

// Posições dos ícones flutuantes no hero
const FLOATING = [
  { key: "instagram", className: "left-[6%] top-[28%] -rotate-12" },
  { key: "youtube", className: "right-[7%] top-[24%] rotate-12" },
  { key: "tiktok", className: "left-[11%] bottom-[14%] rotate-6" },
  { key: "linkedin", className: "right-[12%] bottom-[16%] -rotate-6" },
];

export default function LandingPage() {
  const [modalOpen, setModalOpen] = useState(false);
  const [selected, setSelected] = useState(null);
  const [activePlatform, setActivePlatform] = useState("instagram");

  function openBuyModal(plan, platform) {
    if (!plan.available) return;
    setSelected({ plan, platform });
    setModalOpen(true);
  }

  function goToPlatform(key) {
    setActivePlatform(key);
    document.getElementById("precos")?.scrollIntoView({ behavior: "smooth" });
  }

  return (
    <div className="bg-white text-slate-800 font-sans antialiased min-h-screen">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-md fixed top-0 w-full z-40 border-b border-slate-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <a href="#" className="flex items-center gap-2 text-xl font-black tracking-tight">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-linear-to-br from-fuchsia-600 via-pink-500 to-orange-400 text-white text-sm">
              ↑
            </span>
            <span className="bg-linear-to-r from-indigo-600 to-pink-500 bg-clip-text text-transparent">InstaBoost</span>
          </a>
          <nav className="hidden md:flex space-x-8 text-sm font-medium text-slate-600">
            <a href="#plataformas" className="hover:text-indigo-600 transition">Plataformas</a>
            <a href="#beneficios" className="hover:text-indigo-600 transition">Benefícios</a>
            <a href="#depoimentos" className="hover:text-indigo-600 transition">Depoimentos</a>
            <a href="#precos" className="hover:text-indigo-600 transition">Planos</a>
            <a href="#faq" className="hover:text-indigo-600 transition">FAQ</a>
          </nav>
          <a
            href="#precos"
            className="bg-slate-900 hover:bg-indigo-600 text-white px-4 py-2 rounded-full text-sm font-semibold transition shadow-sm"
          >
            Ver Planos
          </a>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden bg-slate-950 pt-36 pb-24 md:pt-44 md:pb-32">
        {/* Brilhos com as cores das redes */}
        <div className="pointer-events-none absolute -top-40 left-1/4 h-96 w-96 rounded-full bg-pink-600/40 blur-3xl" />
        <div className="pointer-events-none absolute top-20 right-1/4 h-80 w-80 rounded-full bg-indigo-600/40 blur-3xl" />
        <div className="pointer-events-none absolute bottom-0 left-1/3 h-72 w-72 rounded-full bg-cyan-500/20 blur-3xl" />
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(255,255,255,0.06)_1px,transparent_1px)] bg-[size:24px_24px]" />

        {/* Ícones flutuantes */}
        {FLOATING.map((f) => (
          <button
            key={f.key}
            type="button"
            onClick={() => goToPlatform(f.key)}
            aria-label={`Ver planos de ${f.key}`}
            className={`absolute hidden lg:flex h-16 w-16 items-center justify-center rounded-2xl bg-white/10 text-white ring-1 ring-white/20 backdrop-blur transition hover:scale-110 hover:bg-white/20 ${f.className}`}
          >
            <PlatformIcon platform={f.key} className="w-8 h-8" />
          </button>
        ))}

        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1.5 text-xs font-semibold uppercase tracking-wider text-white ring-1 ring-white/20">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
            Entrega rápida e segura
          </span>
          <h1 className="mt-6 text-4xl md:text-6xl lg:text-7xl font-black text-white tracking-tight max-w-4xl mx-auto leading-[1.05]">
            Cresça em{" "}
            <span className="bg-linear-to-r from-fuchsia-400 via-pink-400 to-orange-300 bg-clip-text text-transparent">
              todas as redes
            </span>{" "}
            num só lugar
          </h1>
          <p className="mt-6 text-lg text-slate-300 max-w-2xl mx-auto leading-relaxed">
            Seguidores, curtidas e visualizações para Instagram, YouTube, TikTok e LinkedIn. Mais visibilidade,
            mais credibilidade e mais marcas olhando para você.
          </p>

          <div className="mt-10 flex flex-col sm:flex-row justify-center gap-4">
            <a
              href="#precos"
              className="bg-linear-to-r from-fuchsia-600 via-pink-500 to-orange-400 text-white px-8 py-4 rounded-xl text-base font-bold shadow-lg shadow-pink-500/30 transition hover:-translate-y-0.5"
            >
              Quero Crescer Agora
            </a>
            <a
              href="#beneficios"
              className="bg-white/10 hover:bg-white/15 text-white ring-1 ring-white/20 px-8 py-4 rounded-xl text-base font-bold transition"
            >
              Saiba Mais
            </a>
          </div>

          <div className="mt-12 flex flex-wrap justify-center items-center gap-6 md:gap-12 text-sm text-slate-400 font-medium">
            <div className="flex items-center gap-2">⚡ Entrega em minutos</div>
            <div className="flex items-center gap-2">🔒 Sem pedir senha</div>
            <div className="flex items-center gap-2">⭐ 4.9/5 Avaliações</div>
          </div>
        </div>
      </section>

      {/* Faixa de plataformas */}
      <section id="plataformas" className="relative -mt-12 z-10 scroll-mt-24">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 rounded-3xl bg-white p-3 shadow-2xl shadow-slate-900/10 ring-1 ring-slate-100">
            {PLATFORMS.map((p) => (
              <button
                key={p.key}
                type="button"
                onClick={() => goToPlatform(p.key)}
                className="group flex items-center gap-3 rounded-2xl p-4 text-left transition hover:bg-slate-50"
              >
                <span
                  className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-linear-to-br ${p.theme.gradient} text-white shadow-md transition group-hover:scale-105`}
                >
                  <PlatformIcon platform={p.key} className="w-6 h-6" />
                </span>
                <span>
                  <span className="block font-bold text-slate-900">{p.name}</span>
                  <span className="block text-xs text-slate-500">
                    {p.plans.some((pl) => pl.available) ? "Disponível" : "Em breve"}
                  </span>
                </span>
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* Benefícios */}
      <section id="beneficios" className="py-24 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <h2 className="text-3xl md:text-4xl font-extrabold text-slate-900 tracking-tight">Por que investir no seu perfil?</h2>
            <p className="mt-4 text-slate-600">
              Um perfil volumoso funciona como prova social e atrai naturalmente mais seguidores e clientes orgânicos.
            </p>
          </div>
          <div className="grid md:grid-cols-3 gap-8">
            {BENEFITS.map((b) => (
              <div
                key={b.title}
                className="group relative overflow-hidden bg-slate-50 p-8 rounded-3xl border border-slate-100 transition hover:-translate-y-1 hover:shadow-xl"
              >
                <div className="absolute inset-x-0 top-0 h-1 bg-linear-to-r from-fuchsia-500 via-red-500 via-50% to-sky-600 opacity-0 transition group-hover:opacity-100" />
                <div className="bg-white shadow-sm w-12 h-12 rounded-xl flex items-center justify-center text-xl mb-6">{b.icon}</div>
                <h3 className="text-xl font-bold text-slate-900 mb-3">{b.title}</h3>
                <p className="text-slate-600 text-sm leading-relaxed">{b.text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Planos com abas por rede social */}
      <PlatformTabs active={activePlatform} onChange={setActivePlatform} onBuy={openBuyModal} />

      {/* Depoimentos */}
      <section id="depoimentos" className="py-24 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <h2 className="text-3xl md:text-4xl font-extrabold text-slate-900 tracking-tight">Quem já comprou, aprova!</h2>
            <p className="mt-4 text-slate-600">Veja o resultado de clientes que transformaram a percepção de suas marcas.</p>
          </div>
          <div className="grid md:grid-cols-3 gap-8">
            {TESTIMONIALS.map((t) => (
              <div key={t.handle} className="bg-slate-50 p-8 rounded-3xl border border-slate-100 flex flex-col justify-between">
                <div>
                  <div className="flex text-amber-400 gap-1 mb-4">★★★★★</div>
                  <p className="text-slate-600 text-sm leading-relaxed italic">"{t.text}"</p>
                </div>
                <div className="flex items-center gap-4 mt-6 pt-6 border-t border-slate-200">
                  <div className="w-10 h-10 rounded-full bg-linear-to-br from-fuchsia-500 to-orange-400 flex items-center justify-center font-bold text-white text-sm">
                    {t.initials}
                  </div>
                  <div className="flex-1">
                    <h4 className="font-bold text-slate-900 text-sm">{t.name}</h4>
                    <p className="text-xs text-slate-500">{t.handle}</p>
                  </div>
                  <PlatformIcon platform={t.platform} className="w-5 h-5 opacity-70" />
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="py-24 bg-slate-50">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl md:text-4xl font-extrabold text-slate-900 tracking-tight mb-12 text-center">Dúvidas Frequentes</h2>
          <div className="space-y-4">
            {FAQ.map((item) => (
              <details key={item.q} className="group bg-white p-6 rounded-2xl border border-slate-100 open:shadow-md transition">
                <summary className="flex cursor-pointer list-none items-center justify-between text-lg font-bold text-slate-900">
                  {item.q}
                  <span className="ml-4 text-slate-400 transition group-open:rotate-45">+</span>
                </summary>
                <p className="mt-3 text-slate-600 text-sm leading-relaxed">{item.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      {/* CTA final */}
      <section className="bg-white py-20">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="relative overflow-hidden rounded-[2rem] bg-linear-to-r from-fuchsia-600 via-pink-500 to-orange-400 px-8 py-14 text-center">
            <div className="pointer-events-none absolute -right-10 -top-10 h-48 w-48 rounded-full bg-white/20 blur-2xl" />
            <h2 className="relative text-3xl md:text-4xl font-black text-white">Pronto para o próximo nível?</h2>
            <p className="relative mt-3 text-white/90">Escolha sua rede, informe o @ e acompanhe o crescimento em minutos.</p>
            <a
              href="#precos"
              className="relative mt-8 inline-block rounded-xl bg-white px-8 py-4 font-bold text-slate-900 shadow-lg transition hover:-translate-y-0.5"
            >
              Ver planos
            </a>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-slate-950 text-slate-400 py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between gap-6">
          <div>
            <div className="text-lg font-black text-white">InstaBoost</div>
            <p className="text-sm mt-1">© 2026 InstaBoost. Todos os direitos reservados.</p>
          </div>
          <div className="flex gap-3">
            {PLATFORMS.map((p) => (
              <button
                key={p.key}
                type="button"
                onClick={() => goToPlatform(p.key)}
                aria-label={p.name}
                className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/5 text-slate-300 ring-1 ring-white/10 transition hover:bg-white/10 hover:text-white"
              >
                <PlatformIcon platform={p.key} className="w-5 h-5" />
              </button>
            ))}
          </div>
        </div>
      </footer>

      <BuyModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        pkg={selected?.plan.id}
        title={selected ? `${selected.platform.name} · ${selected.plan.amount} ${selected.plan.unit}` : ""}
        price={selected?.plan.price}
        handleLabel={selected?.platform.handleLabel}
      />
    </div>
  );
}

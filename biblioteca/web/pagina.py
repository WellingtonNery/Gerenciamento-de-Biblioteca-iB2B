"""Página única de demonstração (roteiro dos 5 minutos).

Só apresentação: cada botão chama a API via fetch e mostra o JSON
devolvido. Nenhuma regra aqui. O formulário "Avançar o relógio"
permite mostrar pela interface a devolução atrasada e a multa.
"""

PAGINA = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Biblioteca iB2B</title>
<style>
  :root { --tinta: #1c2430; --fundo: #f4f1ea; --cartao: #ffffff; --ok: #2e7d32; --erro: #b3261e; }
  * { box-sizing: border-box; }
  body { margin: 0; padding: 24px 16px; font: 15px/1.5 system-ui, sans-serif;
         background: var(--fundo); color: var(--tinta); }
  main { max-width: 900px; margin: 0 auto; }
  h1 { margin: 0 0 4px; font-size: 1.5rem; }
  .meta { color: #5a6472; margin-bottom: 20px; }
  section { background: var(--cartao); border: 1px solid #d9d4c8; border-radius: 10px;
            padding: 16px; margin-bottom: 16px; }
  h2 { margin: 0 0 10px; font-size: 1.05rem; }
  form { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; }
  input, select { padding: 7px 9px; border: 1px solid #c4bfb2; border-radius: 7px; min-width: 110px; }
  button { padding: 7px 14px; border: 0; border-radius: 7px; background: var(--tinta);
           color: #fff; cursor: pointer; }
  button:hover { opacity: .9; }
  pre { background: #10151c; color: #d7e3f4; padding: 12px; border-radius: 8px;
        overflow-x: auto; min-height: 44px; white-space: pre-wrap; }
  .ok { outline: 2px solid var(--ok); }
  .erro { outline: 2px solid var(--erro); }
</style>
</head>
<body>
<main>
  <h1>Biblioteca iB2B</h1>
  <p class="meta">perfil <b>{{ perfil }}</b> · banco de cobrança <b>{{ banco }}</b></p>

  <section>
    <h2>Cadastros (R7)</h2>
    <form data-url="/pessoas"><input name="id" placeholder="id pessoa" value="p1">
      <input name="nome" placeholder="nome" value="Ana"><button>Pessoa</button></form>
    <form data-url="/membros"><input name="id" placeholder="id membro" value="p1">
      <input name="nome" placeholder="nome" value="Ana">
      <input name="email" placeholder="e-mail" value="ana@x.com"><button>Membro</button></form>
    <form data-url="/atendentes"><input name="id" placeholder="id atendente" value="p2">
      <input name="nome" placeholder="nome" value="Beto">
      <input name="matricula" placeholder="matrícula" value="A-100"><button>Atendente</button></form>
    <form data-url="/livros"><input name="id" placeholder="id livro" value="l1">
      <input name="titulo" placeholder="título" value="Dom Casmurro">
      <input name="autor" placeholder="autor" value="Machado de Assis"><button>Livro</button></form>
  </section>

  <section>
    <h2>Circulação (R1, R4, R6)</h2>
    <form data-url="/livros/{id}/reservar"><input name="id" placeholder="id livro" value="l1">
      <input name="id_membro" placeholder="id membro" value="p1">
      <input name="id_solicitacao" placeholder="id solicitação (opcional)">
      <button>Reservar</button></form>
    <form data-url="/livros/{id}/emprestar"><input name="id" value="l1">
      <input name="id_membro" value="p1"><button>Emprestar</button></form>
    <form data-url="/livros/{id}/renovar"><input name="id" value="l1">
      <input name="id_membro" placeholder="id membro" value="p1">
      <input name="id_solicitacao" placeholder="id solicitação (opcional)">
      <button>Renovar</button></form>
    <form data-url="/livros/{id}/devolver"><input name="id" value="l1"><button>Devolver</button></form>
    <form data-url="/livros/{id}/inspecao"><input name="id" value="l1">
      <select name="laudo"><option>aprovado</option><option>reparo</option>
        <option>reparo_concluido</option><option>irrecuperavel</option></select>
      <button>Inspeção</button></form>
    <form data-url="/livros/{id}" data-metodo="GET"><input name="id" value="l1">
      <button>Situação</button></form>
  </section>

  <section>
    <h2>Consulta (R9)</h2>
    <form data-url="/consulta" data-metodo="GET"><input name="termo" placeholder="termo" value="dom">
      <button>Consultar catálogo</button></form>
    <form data-url="/metricas" data-metodo="GET"><button>Métricas e indicadores</button></form>
  </section>
  <section>
    <h2>Administração (R2, R5 e relógio da demonstração)</h2>
    {% if admin_protegido %}
    <p class="meta">Rotas protegidas: informe o token de administração.
      <input id="token" type="password" placeholder="ADMIN_TOKEN"></p>
    {% endif %}
    <form data-url="/admin/simulacao" data-metodo="GET" data-admin><input name="dias" value="5">
      <button>Simular multa</button></form>
    <form data-url="/admin/politica" data-admin><select name="id"><option>ORIGINAL</option>
      <option>TETO</option><option>TOLERANCIA</option></select>
      <button>Trocar política</button></form>
    <form data-url="/admin/relogio" data-admin><input name="avancar_dias" value="63" title="63 = 30 do empréstimo + 30 de uma renovação + 3 de atraso">
      <button>Avançar o relógio (dias)</button></form>
    <form data-url="/admin/relogio" data-admin><input type="hidden" name="voltar_ao_normal" value="1">
      <button>Voltar o relógio ao normal</button></form>
    <form data-url="/admin/reprocessar-falhas" data-admin><button>Reprocessar reações que falharam</button></form>
  </section>

  <section>
    <h2>Resposta</h2>
    <pre id="saida">…</pre>
  </section>
</main>

<script>
const saida = document.getElementById("saida");
document.querySelectorAll("form").forEach(form => {
  form.addEventListener("submit", async evento => {
    evento.preventDefault();
    const dados = Object.fromEntries(new FormData(form).entries());
    let url = form.dataset.url.replace("{id}", encodeURIComponent(dados.id ?? ""));
    const metodo = form.dataset.metodo || "POST";
    let opcoes = { method: metodo, headers: {} };
    const token = document.getElementById("token");
    if ("admin" in form.dataset && token) opcoes.headers["X-Admin-Token"] = token.value;
    if (metodo === "GET") {
      const params = new URLSearchParams(dados);
      params.delete("id");
      const texto = params.toString();
      if (texto) url += "?" + texto;
    } else {
      opcoes.headers["Content-Type"] = "application/json";
      opcoes.body = JSON.stringify(dados);
    }
    try {
      const resposta = await fetch(url, opcoes);
      const corpo = await resposta.json();
      saida.textContent = metodo + " " + url + "\\nHTTP " + resposta.status + "\\n\\n" +
        JSON.stringify(corpo, null, 2);
      saida.className = resposta.ok ? "ok" : "erro";
    } catch (erro) {
      saida.textContent = String(erro);
      saida.className = "erro";
    }
  });
});
</script>
</body>
</html>"""

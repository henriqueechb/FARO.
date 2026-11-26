
const formulario = document.getElementById("form-verificacao");
const mensagem = document.getElementById("mensagem");
const botao = document.getElementById("btn-verificar");
const status = document.getElementById("status");
const resultado = document.getElementById("resultado");

const classificacao = document.getElementById("classificacao");
const explicacao = document.getElementById("explicacao");
const rastro = document.getElementById("rastro");
const listaFontes = document.getElementById("fontes");

const btnOuvir = document.getElementById("btn-ouvir");
const btnCompartilhar = document.getElementById("btn-compartilhar");
const btnNova = document.getElementById("btn-nova");

const statusResultado = document.getElementById("status-resultado");

let ultimaVerificacao = "";
let falaAtual = null;

// Interromper leitura por voz

function pararLeitura() {

    falaAtual = null;

    if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
    }

    btnOuvir.textContent = "Ouvir explicação";
}

// Apresentar classificação em linguagem simples

function apresentarClassificacao(valor) {

    classificacao.className = "";

    const tipo = String(valor || "").trim().toLowerCase();

    if (tipo === "falsa" || tipo === "falso") {

        classificacao.textContent = "Informação falsa";
        classificacao.classList.add("falsa");

    } else if (tipo === "verdadeira" || tipo === "verdadeiro") {

        classificacao.textContent = "Informação verdadeira";
        classificacao.classList.add("verdadeira");

    } else if (tipo === "inconclusiva" || !tipo) {

        classificacao.textContent = "Ainda não foi possível confirmar";
        classificacao.classList.add("inconclusiva");

    } else {

        classificacao.textContent = valor;
    }
}

// Verificar informação

formulario.addEventListener("submit", async (event) => {

    event.preventDefault();

    const texto = mensagem.value.trim();

    if (texto.length < 3) {

        status.textContent = "Digite uma informação para verificar.";
        mensagem.focus();

        return;
    }

    pararLeitura();

    botao.disabled = true;
    botao.textContent = "Verificando...";

    status.textContent = "Estamos analisando sua informação.";
    statusResultado.textContent = "";

    resultado.hidden = true;
    ultimaVerificacao = "";

    try {

        const resposta = await fetch("/api/verificar", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                mensagem: texto
            })

        });

        if (!resposta.ok) {
            throw new Error("Não foi possível verificar.");
        }

        const dados = await resposta.json();

        apresentarClassificacao(dados.classificacao);

        explicacao.textContent =
            dados.explicacao || "Explicação não disponível.";

        rastro.textContent =
            dados.rastro || "Origem não identificada.";

        listaFontes.replaceChildren();

        const fontes = Array.isArray(dados.fontes)
            ? dados.fontes
            : [];

        const fontesValidas = [];

        fontes.forEach((fonte) => {

            try {

                const url = new URL(fonte.url);

                if (!["https:", "http:"].includes(url.protocol)) {
                    return;
                }

                const item = document.createElement("li");
                const link = document.createElement("a");

                link.href = url.href;
                link.textContent = fonte.nome || url.href;
                link.target = "_blank";
                link.rel = "noopener noreferrer";

                link.setAttribute(
                    "aria-label",
                    link.textContent + " — abre em nova aba"
                );

                item.appendChild(link);
                listaFontes.appendChild(item);

                fontesValidas.push({
                    nome: fonte.nome || url.href,
                    url: url.href
                });

            } catch {
                return;
            }

        });

        if (fontesValidas.length === 0) {

            const item = document.createElement("li");

            item.textContent =
                "Ainda não encontramos fontes suficientes.";

            listaFontes.appendChild(item);
        }

        ultimaVerificacao =
            "FARO — Resultado da verificação\n\n" +
            "Informação consultada:\n" + texto + "\n\n" +
            classificacao.textContent + "\n\n" +
            explicacao.textContent + "\n\n" +
            "Origem da informação:\n" +
            rastro.textContent + "\n\n" +
            "Fontes para consulta:\n" +
            (
                fontesValidas.length
                    ? fontesValidas.map(
                        f => f.nome + ": " + f.url
                    ).join("\n")
                    : "Fontes insuficientes."
            ) +
            "\n\nNa dúvida, verifique antes de compartilhar.";

        resultado.hidden = false;

        status.textContent = "Verificação concluída.";

        document.getElementById("titulo-resultado").focus();

    } catch (erro) {

        status.textContent =
            "Não conseguimos verificar agora. Tente novamente.";

    } finally {

        botao.disabled = false;
        botao.textContent = "Verificar informação";
    }

});

// Ouvir ou interromper explicação

btnOuvir.addEventListener("click", () => {

    if (!("speechSynthesis" in window)) {

        statusResultado.textContent =
            "Seu navegador não oferece leitura por voz.";

        return;
    }

    if (falaAtual) {

        pararLeitura();

        statusResultado.textContent =
            "Leitura interrompida.";

        return;
    }

    const fala = new SpeechSynthesisUtterance(

        classificacao.textContent + ". " +
        explicacao.textContent

    );

    fala.lang = "pt-BR";
    fala.rate = 0.9;

    fala.onend = () => {

        if (falaAtual !== fala) return;

        falaAtual = null;
        btnOuvir.textContent = "Ouvir explicação";

    };

    fala.onerror = () => {

        if (falaAtual !== fala) return;

        falaAtual = null;
        btnOuvir.textContent = "Ouvir explicação";

        statusResultado.textContent =
            "Não foi possível reproduzir a explicação.";

    };

    window.speechSynthesis.cancel();

    falaAtual = fala;

    btnOuvir.textContent = "Parar leitura";
    statusResultado.textContent = "";

    window.speechSynthesis.speak(fala);

});

// Compartilhar resultado

btnCompartilhar.addEventListener("click", async () => {

    if (!ultimaVerificacao) return;

    try {

        if (navigator.share) {

            await navigator.share({
                title: "Verificação FARO",
                text: ultimaVerificacao
            });

        } else if (navigator.clipboard) {

            await navigator.clipboard.writeText(
                ultimaVerificacao
            );

            statusResultado.textContent =
                "Resultado copiado. Você pode enviá-lo pelo WhatsApp.";

        } else {

            statusResultado.textContent =
                "Selecione e copie o resultado manualmente.";

        }

    } catch (erro) {

        if (erro.name !== "AbortError") {

            statusResultado.textContent =
                "Não foi possível compartilhar o resultado.";

        }

    }

});

// Nova verificação

btnNova.addEventListener("click", () => {

    pararLeitura();

    formulario.reset();

    resultado.hidden = true;

    status.textContent = "";
    statusResultado.textContent = "";

    ultimaVerificacao = "";

    mensagem.focus();

});

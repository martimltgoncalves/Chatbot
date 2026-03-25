import ollama
import json
import os
from datetime import datetime
from pathlib import Path

# ─────────────────────────────────────────
#  CONFIGURAÇÃO
# ─────────────────────────────────────────
DEFAULT_MODEL = "llama3"
CONVERSATIONS_DIR = Path("conversations")
CONVERSATIONS_DIR.mkdir(exist_ok=True)

DEFAULT_SYSTEM_PROMPT = """És um assistente útil, honesto e direto.
Respondes sempre em português de Portugal, de forma clara e concisa.
Se não souberes algo, dizes que não sabes em vez de inventar."""


# ─────────────────────────────────────────
#  CLASSE PRINCIPAL
# ─────────────────────────────────────────
class Chatbot:
    def __init__(self, model: str = DEFAULT_MODEL, system_prompt: str = DEFAULT_SYSTEM_PROMPT):
        self.model = model
        self.system_prompt = system_prompt
        self.history: list[dict] = []
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    def chat(self, user_message: str) -> str:
        """Envia mensagem e recebe resposta com streaming."""
        self.history.append({"role": "user", "content": user_message})

        messages = [{"role": "system", "content": self.system_prompt}] + self.history

        print("\n\033[94mAssistente:\033[0m ", end="", flush=True)

        full_response = ""
        try:
            stream = ollama.chat(
                model=self.model,
                messages=messages,
                stream=True,
            )
            for chunk in stream:
                token = chunk["message"]["content"]
                print(token, end="", flush=True)
                full_response += token
        except Exception as e:
            error_msg = f"[Erro: {e}]"
            print(error_msg)
            full_response = error_msg

        print()  # nova linha após resposta
        self.history.append({"role": "assistant", "content": full_response})
        return full_response

    def save_conversation(self):
        """Guarda a conversa atual em JSON."""
        if not self.history:
            print("Sem conversa para guardar.")
            return

        filepath = CONVERSATIONS_DIR / f"conversa_{self.session_id}.json"
        data = {
            "session_id": self.session_id,
            "model": self.model,
            "system_prompt": self.system_prompt,
            "timestamp": datetime.now().isoformat(),
            "messages": self.history,
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"\n\033[92m✓ Conversa guardada em: {filepath}\033[0m")

    def load_conversation(self, filepath: str):
        """Carrega uma conversa anterior."""
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.history = data["messages"]
        self.model = data["model"]
        self.system_prompt = data["system_prompt"]
        print(f"\033[92m✓ Conversa carregada: {len(self.history)} mensagens\033[0m")

    def clear_history(self):
        """Limpa o histórico mantendo o system prompt."""
        self.history = []
        print("\033[93m✓ Histórico limpo.\033[0m")

    def show_history(self):
        """Mostra o histórico resumido."""
        if not self.history:
            print("Sem histórico.")
            return
        print(f"\n\033[93m── Histórico ({len(self.history)} msgs) ──\033[0m")
        for msg in self.history:
            role = "Tu" if msg["role"] == "user" else "Bot"
            preview = msg["content"][:80].replace("\n", " ")
            print(f"  [{role}] {preview}{'...' if len(msg['content']) > 80 else ''}")


# ─────────────────────────────────────────
#  INTERFACE DE LINHA DE COMANDOS
# ─────────────────────────────────────────
HELP_TEXT = """
\033[96mComandos disponíveis:\033[0m
  /ajuda       — Mostra esta ajuda
  /historico   — Mostra o histórico da conversa
  /limpar      — Limpa o histórico
  /guardar     — Guarda a conversa atual em ficheiro
  /carregar    — Carrega uma conversa anterior
  /system      — Altera o system prompt
  /modelo      — Altera o modelo (ex: llama3, mistral)
  /sair        — Termina o chatbot
"""

def main():
    print("\033[1m\033[96m")
    print("╔═══════════════════════════════════╗")
    print("║         🤖  CHATBOT LOCAL         ║")
    print("║      Powered by Ollama + LLaMA    ║")
    print("╚═══════════════════════════════════╝")
    print("\033[0m")
    print(f"Modelo: \033[93m{DEFAULT_MODEL}\033[0m  |  Escreve \033[96m/ajuda\033[0m para ver comandos\n")

    bot = Chatbot()

    while True:
        try:
            user_input = input("\033[92mTu:\033[0m ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\033[93mA sair...\033[0m")
            bot.save_conversation()
            break

        if not user_input:
            continue

        # ── Comandos ──
        if user_input == "/ajuda":
            print(HELP_TEXT)

        elif user_input == "/historico":
            bot.show_history()

        elif user_input == "/limpar":
            bot.clear_history()

        elif user_input == "/guardar":
            bot.save_conversation()

        elif user_input == "/carregar":
            files = list(CONVERSATIONS_DIR.glob("*.json"))
            if not files:
                print("Sem conversas guardadas.")
            else:
                print("\nConversas disponíveis:")
                for i, f in enumerate(files):
                    print(f"  [{i}] {f.name}")
                idx = input("Escolhe o número: ").strip()
                if idx.isdigit() and int(idx) < len(files):
                    bot.load_conversation(files[int(idx)])

        elif user_input == "/system":
            print(f"System prompt atual:\n  {bot.system_prompt}\n")
            novo = input("Novo system prompt (Enter para manter): ").strip()
            if novo:
                bot.system_prompt = novo
                print("\033[92m✓ System prompt atualizado.\033[0m")

        elif user_input == "/modelo":
            print(f"Modelo atual: {bot.model}")
            novo = input("Novo modelo (ex: llama3, mistral, phi3): ").strip()
            if novo:
                bot.model = novo
                print(f"\033[92m✓ Modelo alterado para: {novo}\033[0m")

        elif user_input == "/sair":
            bot.save_conversation()
            print("\033[93mAté logo! 👋\033[0m")
            break

        else:
            bot.chat(user_input)


if __name__ == "__main__":
    main()
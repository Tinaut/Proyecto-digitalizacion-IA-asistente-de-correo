#!/usr/bin/env python3
"""
Gmail AI Assistant & Classifier - Script Principal
Automatiza la lectura de correos no leídos, clasificación con Gemini y creación de borradores.
"""

import argparse
import os
import sys
from dotenv import load_dotenv

# Cargar variables de entorno desde script/.env o .env
current_dir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(current_dir, '.env'))
load_dotenv(os.path.join(os.path.dirname(current_dir), '.env'))

# Importar módulos locales
from src.auth import get_gmail_service
from src.gemini_service import analyze_and_draft_reply
from src.gmail_service import (
    list_unread_messages,
    get_message_details,
    ensure_label_exists,
    apply_label_to_message,
    create_reply_draft,
    mark_message_as_read
)

# Colores de consola
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

def print_banner():
    print(f"\n{BOLD}{CYAN}===================================================={RESET}")
    print(f"{BOLD}{CYAN}  🤖 Gmail AI Assistant & Classifier (Gemini)      {RESET}")
    print(f"{BOLD}{CYAN}===================================================={RESET}\n")

def parse_args():
    parser = argparse.ArgumentParser(
        description="Analiza correos no leídos de Gmail con Gemini, los clasifica y crea borradores."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Modo simulación: analiza con Gemini y muestra los resultados sin modificar Gmail."
    )
    parser.add_argument(
        "--max",
        type=int,
        default=int(os.getenv("MAX_EMAILS_PER_RUN", 5)),
        help="Número máximo de correos no leídos a procesar (por defecto 5)."
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Pregunta confirmación antes de guardar cada borrador en Gmail."
    )
    parser.add_argument(
        "--mark-read",
        action="store_true",
        default=os.getenv("MARK_AS_READ", "false").lower() == "true",
        help="Marca el correo como leído tras generar el borrador."
    )
    return parser.parse_args()

def main():
    print_banner()
    args = parse_args()

    # Validar API Key de Gemini
    if not os.getenv("GEMINI_API_KEY"):
        print(f"{RED}❌ Error: No se encontró la variable GEMINI_API_KEY.{RESET}")
        print(f"Por favor añade tu clave en {BOLD}script/.env{RESET} o expórtala en tu terminal.")
        sys.exit(1)

    # 1. Autenticación con Gmail
    try:
        print(f"{CYAN}Conectando con la API de Gmail...{RESET}")
        service = get_gmail_service()
        print(f"{GREEN}✓ Conexión establecida con Gmail.{RESET}\n")
    except Exception as e:
        print(f"{RED}❌ Error al conectar con Gmail: {e}{RESET}")
        sys.exit(1)

    # 2. Buscar correos no leídos
    print(f"Buscando correos no leídos en INBOX (máx: {args.max})...")
    messages = list_unread_messages(service, max_results=args.max)

    if not messages:
        print(f"{GREEN}🎉 ¡Todo al día! No hay correos no leídos pendientes.{RESET}\n")
        return

    print(f"{YELLOW}📥 Se encontraron {len(messages)} correo(s) para procesar.{RESET}\n")
    if args.dry_run:
        print(f"{YELLOW}⚠️  MODO DRY-RUN ACTIVADO: No se aplicarán cambios reales en Gmail.{RESET}\n")

    signature_name = os.getenv("SIGNATURE_NAME", "Equipo de Soporte")
    default_lang = os.getenv("DEFAULT_LANGUAGE", "es")
    auto_apply_labels = os.getenv("AUTO_APPLY_LABELS", "true").lower() == "true"
    create_drafts = os.getenv("CREATE_DRAFTS", "true").lower() == "true"

    processed_count = 0
    drafts_created = 0

    # 3. Procesar cada correo
    for idx, msg_info in enumerate(messages, 1):
        msg_id = msg_info['id']
        print(f"{BOLD}----------------------------------------------------{RESET}")
        print(f"{BOLD}[{idx}/{len(messages)}] Obteniendo correo ID: {msg_id}{RESET}")

        try:
            email_data = get_message_details(service, msg_id)
            print(f"  {BOLD}De:{RESET} {email_data['sender']}")
            print(f"  {BOLD}Asunto:{RESET} {email_data['subject']}")
            print(f"  {BOLD}Fecha:{RESET} {email_data['date']}")
            
            preview = email_data['body'][:160].replace('\n', ' ')
            print(f"  {DIM}Vista previa: {preview}...{RESET}")

            # 4. Enviar a Gemini para análisis y redacción
            print(f"\n  🧠 {CYAN}Analizando correo con gemini-3.8-flash (esperando respuesta de la IA)...{RESET}", flush=True)
            analysis = analyze_and_draft_reply(
                sender=email_data['sender'],
                subject=email_data['subject'],
                date=email_data['date'],
                body=email_data['body'],
                signature_name=signature_name,
                language=default_lang
            )

            # Mostrar resultado del análisis
            priority_color = RED if analysis.prioridad == "Alta" else (YELLOW if analysis.prioridad == "Media" else GREEN)
            print(f"  🏷️  {BOLD}Categoría:{RESET} {CYAN}{analysis.categoria}{RESET}")
            print(f"  ⚡ {BOLD}Prioridad:{RESET} {priority_color}{analysis.prioridad}{RESET}")
            print(f"  📝 {BOLD}Resumen:{RESET} {analysis.resumen}")
            print(f"  🎯 {BOLD}Acción sugerida:{RESET} {analysis.accion_recomendada}")

            if analysis.puntos_clave:
                print(f"  📌 {BOLD}Puntos clave:{RESET}")
                for pk in analysis.puntos_clave:
                    print(f"     - {pk}")

            # 5. Aplicar etiqueta de categoría en Gmail
            if not args.dry_run and auto_apply_labels:
                label_name = f"IA/{analysis.categoria}"
                try:
                    label_id = ensure_label_exists(service, label_name)
                    apply_label_to_message(service, msg_id, label_id)
                    print(f"  🏷️  {GREEN}Etiqueta '{label_name}' aplicada en Gmail.{RESET}")
                except Exception as lbl_err:
                    print(f"  ⚠️  No se pudo aplicar la etiqueta: {lbl_err}")

            # 6. Crear borrador de respuesta
            if analysis.requiere_respuesta and analysis.borrador_respuesta:
                print(f"\n  ✉️  {BOLD}Borrador de respuesta redactado por Gemini:{RESET}")
                print(f"  {DIM}\"\"\"{RESET}")
                for line in analysis.borrador_respuesta.split('\n'):
                    print(f"    {line}")
                print(f"  {DIM}\"\"\"{RESET}\n")

                should_save = True
                if args.interactive:
                    confirm = input(f"  ¿Deseas guardar este borrador en Gmail? [{GREEN}S{RESET}/n]: ").strip().lower()
                    should_save = confirm in ['', 's', 'si', 'y', 'yes']

                if not args.dry_run and create_drafts and should_save:
                    try:
                        create_reply_draft(
                            service=service,
                            thread_id=email_data['thread_id'],
                            original_message_id_header=email_data['message_id_header'],
                            recipient=email_data['sender'],
                            subject=email_data['subject'],
                            reply_body=analysis.borrador_respuesta
                        )
                        drafts_created += 1
                        print(f"  💾 {GREEN}¡Borrador guardado con éxito en Gmail (asociado al hilo)!{RESET}")
                    except Exception as draft_err:
                        print(f"  ❌ Error al guardar borrador: {draft_err}")
                elif args.dry_run:
                    print(f"  💾 {YELLOW}(Simulación) Borrador listo para guardarse en Gmail.{RESET}")
            else:
                print(f"  ℹ️  Este correo no requiere respuesta automática.")

            # 7. Marcar como leído si está configurado
            if not args.dry_run and args.mark_read:
                mark_message_as_read(service, msg_id)
                print(f"  👁️  {DIM}Correo marcado como leído.{RESET}")

            processed_count += 1

        except Exception as msg_err:
            print(f"  ❌ Error procesando correo {msg_id}: {msg_err}")

        print("")

    # Resumen final
    print(f"{BOLD}{GREEN}===================================================={RESET}")
    print(f"{BOLD}{GREEN}  Procesamiento completado con éxito!             {RESET}")
    print(f"  - Correos analizados: {processed_count}")
    print(f"  - Borradores creados: {drafts_created}")
    print(f"{BOLD}{GREEN}===================================================={RESET}\n")

if __name__ == "__main__":
    main()

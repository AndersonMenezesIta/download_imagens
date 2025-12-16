import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import requests
from bs4 import BeautifulSoup
import os
from urllib.parse import urljoin
import threading
from pathlib import Path

class ImageDownloaderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Download de Imagens de Sites")
        self.root.geometry("600x500")
        self.root.resizable(True, True)
        
        # Variáveis
        self.output_folder = tk.StringVar(value="downloaded_images")
        self.url_var = tk.StringVar()
        self.is_downloading = False
        
        self.setup_ui()
        
    def setup_ui(self):
        # Frame principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configurar grid
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # URL Input
        ttk.Label(main_frame, text="URL do Site:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        self.url_entry = ttk.Entry(main_frame, textvariable=self.url_var, width=50)
        self.url_entry.grid(row=0, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Pasta de destino
        ttk.Label(main_frame, text="Pasta de Destino:").grid(row=1, column=0, sticky=tk.W, pady=(0, 5))
        self.folder_entry = ttk.Entry(main_frame, textvariable=self.output_folder, width=40)
        self.folder_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        self.browse_button = ttk.Button(main_frame, text="Procurar", command=self.browse_folder)
        self.browse_button.grid(row=1, column=2, padx=(5, 0), pady=(0, 5))
        
        # Botão de download
        self.download_button = ttk.Button(main_frame, text="Baixar Imagens", command=self.start_download)
        self.download_button.grid(row=2, column=0, columnspan=3, pady=10)
        
        # Barra de progresso
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Área de status/log
        ttk.Label(main_frame, text="Status:").grid(row=4, column=0, sticky=tk.W)
        self.status_text = scrolledtext.ScrolledText(main_frame, height=15, width=70)
        self.status_text.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(5, 0))
        
        # Configurar expansão
        main_frame.rowconfigure(5, weight=1)
        
    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_folder.set(folder)
    
    def log_message(self, message):
        """Adiciona mensagem ao log de status"""
        self.status_text.insert(tk.END, message + "\n")
        self.status_text.see(tk.END)
        self.root.update_idletasks()
    
    def start_download(self):
        """Inicia o download em uma thread separada"""
        if self.is_downloading:
            return
            
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Erro", "Por favor, insira uma URL válida.")
            return
        
        self.is_downloading = True
        self.download_button.config(text="Baixando...", state="disabled")
        self.progress.start()
        self.status_text.delete(1.0, tk.END)
        
        # Executar download em thread separada
        thread = threading.Thread(target=self.download_images, args=(url,))
        thread.daemon = True
        thread.start()
    
    def download_images(self, url):
        """Função principal de download de imagens"""
        try:
            output_folder = self.output_folder.get()
            
            # Criar pasta se não existir
            if not os.path.exists(output_folder):
                os.makedirs(output_folder)
                self.log_message(f"Pasta criada: {output_folder}")
            
            self.log_message(f"Acessando: {url}")
            
            # Fazer requisição
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            self.log_message("Página carregada com sucesso!")
            
            # Parsear HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            img_tags = soup.find_all('img')
            
            self.log_message(f"Encontradas {len(img_tags)} tags de imagem")
            
            downloaded_count = 0
            
            for i, img_tag in enumerate(img_tags):
                img_url = img_tag.get('src')
                if not img_url:
                    continue
                
                # Resolver URLs relativas
                full_img_url = urljoin(url, img_url)
                
                try:
                    self.log_message(f"Baixando ({i+1}/{len(img_tags)}): {os.path.basename(full_img_url)}")
                    
                    img_response = requests.get(full_img_url, timeout=10)
                    img_response.raise_for_status()
                    
                    # Determinar nome do arquivo
                    img_name = os.path.basename(full_img_url)
                    if not img_name or '.' not in img_name:
                        img_name = f"image_{i+1}.jpg"
                    
                    img_path = os.path.join(output_folder, img_name)
                    
                    # Salvar imagem
                    with open(img_path, 'wb') as handler:
                        handler.write(img_response.content)
                    
                    downloaded_count += 1
                    self.log_message(f"✓ Salva: {img_name}")
                    
                except requests.exceptions.RequestException as e:
                    self.log_message(f"✗ Erro ao baixar {full_img_url}: {e}")
                except Exception as e:
                    self.log_message(f"✗ Erro inesperado: {e}")
            
            self.log_message(f"\n=== DOWNLOAD CONCLUÍDO ===")
            self.log_message(f"Total de imagens baixadas: {downloaded_count}")
            self.log_message(f"Pasta de destino: {output_folder}")
            
            # Mostrar mensagem de sucesso
            self.root.after(0, lambda: messagebox.showinfo("Sucesso", 
                f"Download concluído!\n{downloaded_count} imagens baixadas em:\n{output_folder}"))
            
        except requests.exceptions.RequestException as e:
            error_msg = f"Erro ao acessar a URL: {e}"
            self.log_message(error_msg)
            self.root.after(0, lambda: messagebox.showerror("Erro", error_msg))
        except Exception as e:
            error_msg = f"Erro inesperado: {e}"
            self.log_message(error_msg)
            self.root.after(0, lambda: messagebox.showerror("Erro", error_msg))
        finally:
            # Restaurar interface
            self.root.after(0, self.finish_download)
    
    def finish_download(self):
        """Restaura a interface após o download"""
        self.is_downloading = False
        self.download_button.config(text="Baixar Imagens", state="normal")
        self.progress.stop()

def main():
    root = tk.Tk()
    app = ImageDownloaderGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()


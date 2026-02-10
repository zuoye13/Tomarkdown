import sys
import os
import requests
import markdown
from bs4 import BeautifulSoup
from markdownify import markdownify as md
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLineEdit, QPushButton, QTextEdit,
                             QFileDialog, QMessageBox, QSplitter, QLabel, QMenu)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QAction


class FinalMarkdownTool(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Tomarkdown')
        self.setGeometry(100, 100, 1300, 850)
        self.current_full_html = ""  # 存储带样式的完整HTML
        self.initUI()

    def initUI(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # --- 顶部输入栏 ---
        top_bar = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("粘贴网页 URL...")
        self.btn_convert = QPushButton("🚀 开始抓取")

        # --- 核心：带下拉箭头的保存按钮 ---
        self.save_btn = QPushButton("💾 保存文件 ")
        self.save_menu = QMenu(self)

        # 添加三个选项
        act_md = QAction("保存为 Markdown (.md)", self)
        act_html = QAction("保存为 离线网页 (.html)", self)
        act_pdf = QAction("导出为 PDF 文档 (.pdf)", self)

        self.save_menu.addAction(act_md)
        self.save_menu.addAction(act_html)
        self.save_menu.addAction(act_pdf)
        self.save_btn.setMenu(self.save_menu)  # 绑定菜单
        self.save_btn.setEnabled(False)

        top_bar.addWidget(self.url_input)
        top_bar.addWidget(self.btn_convert)
        top_bar.addWidget(self.save_btn)
        layout.addLayout(top_bar)

        # --- 中部预览区 ---
        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.src_editor = QTextEdit()
        self.preview_view = QWebEngineView()
        splitter.addWidget(self.src_editor)
        splitter.addWidget(self.preview_view)
        splitter.setSizes([500, 800])
        layout.addWidget(splitter)

        # 信号绑定
        self.btn_convert.clicked.connect(self.do_convert)
        self.src_editor.textChanged.connect(self.update_preview)
        act_md.triggered.connect(lambda: self.save_logic("md"))
        act_html.triggered.connect(lambda: self.save_logic("html"))
        act_pdf.triggered.connect(lambda: self.save_logic("pdf"))

    def update_preview(self):
        content = self.src_editor.toPlainText()
        style = """
        <style>
            body { font-family: sans-serif; line-height: 1.6; padding: 30px; max-width: 800px; margin: auto; }
            img { max-width: 100%; border-radius: 5px; }
            pre { background: #f6f8fa; padding: 15px; border-radius: 6px; border: 1px solid #ddd; }
            code { color: #e83e8c; background: rgba(27,31,35,0.05); padding: 2px 4px; }
        </style>
        """
        html_body = markdown.markdown(content, extensions=['fenced_code', 'tables'])
        self.current_full_html = f"<html><head>{style}</head><body>{html_body}</body></html>"
        self.preview_view.setHtml(self.current_full_html)

    def do_convert(self):
        url = self.url_input.text().strip()
        if not url: return
        self.btn_convert.setEnabled(False)
        try:
            res = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)
            soup = BeautifulSoup(res.text, 'html.parser')
            for s in soup(['script', 'style', 'nav', 'footer']): s.decompose()
            main = soup.find('article') or soup.body
            self.src_editor.setPlainText(md(str(main), heading_style="ATX"))
            self.save_btn.setEnabled(True)
            self.statusBar().showMessage("抓取完成")
        except Exception as e:
            QMessageBox.critical(self, "错误", str(e))
        finally:
            self.btn_convert.setEnabled(True)

    def save_logic(self, fmt):
        """处理三种不同的保存逻辑"""
        path, _ = QFileDialog.getSaveFileName(self, "保存文件", "未命名", f"{fmt.upper()} (*.{fmt})")
        if not path: return

        save_dir = os.path.dirname(path)

        if fmt == "md":
            # 保存并尝试下载图片（可选）
            with open(path, 'w', encoding='utf-8') as f:
                f.write(self.src_editor.toPlainText())

        elif fmt == "html":
            # 核心：真正的离线化保存
            final_soup = BeautifulSoup(self.current_full_html, 'html.parser')
            self.statusBar().showMessage("正在下载图片实现真正离线...")
            fixed_soup = self.download_images(final_soup, save_dir)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(str(fixed_soup))

        elif fmt == "pdf":
            self.preview_view.page().printToPdf(path)

        QMessageBox.information(self, "成功", f"已保存为 {fmt} 格式")

    def download_images(self, soup, save_dir):
        """将图片下载到本地 images 文件夹"""
        img_dir = os.path.join(save_dir, "images")
        if not os.path.exists(img_dir): os.makedirs(img_dir)

        for idx, img in enumerate(soup.find_all('img')):
            src = img.get('src')
            if not src: continue
            try:
                img_data = requests.get(src, timeout=5).content
                ext = ".jpg"  # 简化处理
                img_name = f"offline_{idx}{ext}"
                with open(os.path.join(img_dir, img_name), 'wb') as f:
                    f.write(img_data)
                img['src'] = f"images/{img_name}"  # 修改为本地相对路径
            except:
                continue
        return soup


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = FinalMarkdownTool()
    ex.show()
    sys.exit(app.exec())
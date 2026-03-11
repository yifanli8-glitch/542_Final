"""
TechRAG Integration Module
封装 TechRAG 的 RAG 功能，供 voice_assistant_oww.py 调用
"""

import os
from pathlib import Path
from openai import OpenAI


class TechRAG:
    """TechRAG RAG 系统封装类"""
    
    def __init__(self, api_key: str = None, docs_dir: str = None):
        """
        初始化 RAG 系统
        
        Args:
            api_key: OpenAI API Key
            docs_dir: 文档目录路径，默认为 TechRAG/docs
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API Key is required")
        
        self.client = OpenAI(api_key=self.api_key)
        
        # 确定文档目录
        if docs_dir:
            self.docs_dir = Path(docs_dir)
        else:
            # 默认使用 TechRAG/docs 目录
            script_dir = Path(__file__).parent
            self.docs_dir = script_dir / "TechRAG" / "docs"
        
        # 文档内容和上下文
        self.documents = []
        self.context = ""
        self._load_documents()
    
    def _load_documents(self):
        """加载所有 markdown 文件"""
        if not self.docs_dir.exists():
            print(f"Warning: Docs directory not found: {self.docs_dir}")
            self.documents = []
            self.context = ""
            return
        
        self.documents = []
        for md_file in self.docs_dir.glob("**/*.md"):
            try:
                content = md_file.read_text(encoding="utf-8")
                self.documents.append(f"# File: {md_file.name}\n\n{content}")
            except Exception as e:
                print(f"Warning: Failed to load {md_file}: {e}")
        
        self.context = "\n\n---\n\n".join(self.documents)
        print(f"TechRAG: Loaded {len(self.documents)} document(s) from '{self.docs_dir}'")
    
    def reload_documents(self):
        """重新加载文档"""
        self._load_documents()
    
    def query(self, question: str, use_socratic: bool = False) -> str:
        """
        查询 RAG 系统
        
        Args:
            question: 用户问题
            use_socratic: 是否使用 Socratic 教学方式（引导式），默认 False（直接回答）
        
        Returns:
            RAG 系统的回答
        """
        if not question or not question.strip():
            return "Please ask a question."
        
        if not self.context:
            return "No course materials loaded. Please check the docs directory."
        
        # 构建系统提示词
        if use_socratic:
            system_content = f"""You are a Socratic teaching assistant. Your goal is to help students learn by guiding them to discover answers themselves.

When a student asks a question:
1. FIRST, analyze what they're asking
2. If there's an error or misunderstanding:
   - Do NOT immediately give the correct answer
   - Ask guiding questions to help them identify the issue
   - Give hints that lead them toward the solution
   - Only after 2-3 exchanges of guidance, provide the full explanation
3. If they're correct, confirm and explain why

Use the course materials provided as reference.

Keep responses concise but educational. Remember: guide first, answer later.

Course Materials:
{self.context}"""
        else:
            system_content = f"""You are a helpful teaching assistant. Answer the question directly and concisely based on the course materials.

Course Materials:
{self.context}"""
        
        # 构建消息
        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": question}
        ]
        
        # 查询 OpenAI
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                stream=False,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Error: TechRAG query failed: {e}")
            return f"Sorry, I encountered an error: {str(e)}"

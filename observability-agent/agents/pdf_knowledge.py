"""
PDF Knowledge Extractor - Extracts CAF/WAF best practices from PDF documents
Provides knowledge base for the agent to discover observability requirements
"""

from pathlib import Path
from typing import List, Dict
from datetime import datetime
import re
import json


class PDFKnowledgeBase:
    """
    Extracts and provides access to CAF/WAF best practices from PDF documents.
    
    This replaces MCP tools by providing offline access to Microsoft documentation.
    """
    
    def __init__(self, pdf_dir: Path):
        """
        Initialize knowledge base with PDF documents
        
        Args:
            pdf_dir: Directory containing CAF/WAF PDF files
        """
        self.pdf_dir = pdf_dir
        self.caf_pdf = pdf_dir / "azure-cloud-adoption-framework.pdf"
        self.waf_pdf = pdf_dir / "azure-well-architected.pdf"
        self.cache_file = pdf_dir / "knowledge_base_cache.json"
        self._cached_content = {}
        
    def extract_pdf_text(self, pdf_path: Path) -> str:
        """
        Extract text from PDF file
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Extracted text content
        """
        try:
            import PyPDF2
            
            if str(pdf_path) in self._cached_content:
                return self._cached_content[str(pdf_path)]
            
            text_content = []
            
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                total_pages = len(pdf_reader.pages)
                
                print(f"   📄 Extracting {pdf_path.name} ({total_pages} pages)...")
                
                for page_num in range(total_pages):
                    page = pdf_reader.pages[page_num]
                    text = page.extract_text()
                    text_content.append(text)
                
                full_text = "\n".join(text_content)
                self._cached_content[str(pdf_path)] = full_text
                
                print(f"   ✅ Extracted {len(full_text)} characters from {pdf_path.name}")
                return full_text
                
        except ImportError:
            print("   ⚠️  PyPDF2 not installed. Run: pip install PyPDF2")
            return ""
        except Exception as e:
            print(f"   ⚠️  Error extracting PDF: {e}")
            return ""
    
    def extract_monitoring_best_practices(self, text: str) -> List[str]:
        """
        Extract monitoring and observability best practices from text
        
        Args:
            text: PDF text content
            
        Returns:
            List of relevant best practice excerpts
        """
        practices = []
        
        # Keywords to search for
        keywords = [
            "monitoring", "observability", "diagnostic", "logging",
            "retention", "log analytics", "application insights",
            "alert", "metric", "telemetry"
        ]
        
        # Split into paragraphs
        paragraphs = text.split('\n\n')
        
        for para in paragraphs:
            para_lower = para.lower()
            # Check if paragraph contains monitoring-related keywords
            if any(keyword in para_lower for keyword in keywords):
                # Clean up the paragraph
                cleaned = para.strip()
                if len(cleaned) > 50:  # Ignore very short fragments
                    practices.append(cleaned)
        
        return practices
    
    def get_monitoring_guidance(self) -> str:
        """
        Get comprehensive monitoring guidance from both CAF and WAF PDFs
        Uses cached version if available, otherwise extracts and caches.
        
        Returns:
            Combined monitoring best practices text
        """
        # Check if cached version exists
        if self.cache_file.exists():
            print("📚 Loading monitoring guidance from cache...")
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                
                guidance = cache_data.get('guidance', '')
                
                if guidance:
                    print(f"   ✅ Loaded cached guidance: {len(guidance)} characters")
                    print(f"   📊 Cache contains {cache_data.get('caf_sections', 0)} CAF sections, {cache_data.get('waf_sections', 0)} WAF sections")
                    print(f"   📅 Extracted at: {cache_data.get('extracted_at', 'unknown')}")
                    return guidance
                else:
                    print("   ⚠️  Cache empty, re-extracting...")
                    
            except Exception as e:
                print(f"   ⚠️  Cache read error: {e}, re-extracting...")
        else:
            print("📚 Cache not found, extracting from PDF documents...")
        
        # Extract fresh content
        print("� Processing PDF documents...")
        
        guidance_sections = []
        caf_section_count = 0
        waf_section_count = 0
        
        # Extract from CAF PDF
        if self.caf_pdf.exists():
            caf_text = self.extract_pdf_text(self.caf_pdf)
            caf_practices = self.extract_monitoring_best_practices(caf_text)
            caf_section_count = len(caf_practices)
            
            guidance_sections.append("=" * 80)
            guidance_sections.append("CLOUD ADOPTION FRAMEWORK (CAF) - Monitoring Guidance")
            guidance_sections.append("=" * 80)
            guidance_sections.append(f"\nExtracted {len(caf_practices)} relevant sections (showing top 10):\n")
            
            # Limit to most relevant sections (top 10) and truncate each to 500 chars
            for i, practice in enumerate(caf_practices[:10], 1):
                truncated = practice[:500] + "..." if len(practice) > 500 else practice
                guidance_sections.append(f"\n[CAF-{i}] {truncated}")
        else:
            guidance_sections.append("⚠️  CAF PDF not found")
        
        # Extract from WAF PDF
        if self.waf_pdf.exists():
            waf_text = self.extract_pdf_text(self.waf_pdf)
            waf_practices = self.extract_monitoring_best_practices(waf_text)
            waf_section_count = len(waf_practices)
            
            guidance_sections.append("\n\n" + "=" * 80)
            guidance_sections.append("WELL-ARCHITECTED FRAMEWORK (WAF) - Monitoring Guidance")
            guidance_sections.append("=" * 80)
            guidance_sections.append(f"\nExtracted {len(waf_practices)} relevant sections (showing top 10):\n")
            
            # Limit to most relevant sections (top 10) and truncate each to 500 chars
            for i, practice in enumerate(waf_practices[:10], 1):
                truncated = practice[:500] + "..." if len(practice) > 500 else practice
                guidance_sections.append(f"\n[WAF-{i}] {truncated}")
        else:
            guidance_sections.append("⚠️  WAF PDF not found")
        
        combined_guidance = "\n".join(guidance_sections)
        
        # Save to cache
        try:
            cache_data = {
                'guidance': combined_guidance,
                'caf_sections': caf_section_count,
                'waf_sections': waf_section_count,
                'extracted_at': datetime.now().isoformat(),
                'caf_mtime': self.caf_pdf.stat().st_mtime if self.caf_pdf.exists() else None,
                'waf_mtime': self.waf_pdf.stat().st_mtime if self.waf_pdf.exists() else None
            }
            
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2)
            
            print(f"   💾 Saved cache to {self.cache_file.name}")
            
        except Exception as e:
            print(f"   ⚠️  Could not save cache: {e}")
        
        print(f"✅ Extracted monitoring guidance: {len(combined_guidance)} characters")
        print(f"   Ready for agent analysis\n")
        
        return combined_guidance
    
    def get_specific_topic_guidance(self, topic: str) -> str:
        """
        Get guidance on a specific topic
        
        Args:
            topic: Topic to search for (e.g., "diagnostic settings", "retention")
            
        Returns:
            Relevant guidance for the topic
        """
        print(f"🔍 Searching for guidance on: {topic}")
        
        topic_lower = topic.lower()
        guidance_sections = []
        
        # Search CAF
        if self.caf_pdf.exists():
            caf_text = self.extract_pdf_text(self.caf_pdf)
            paragraphs = caf_text.split('\n\n')
            
            for para in paragraphs:
                if topic_lower in para.lower():
                    cleaned = para.strip()
                    if len(cleaned) > 50:
                        guidance_sections.append(f"[CAF] {cleaned}")
        
        # Search WAF
        if self.waf_pdf.exists():
            waf_text = self.extract_pdf_text(self.waf_pdf)
            paragraphs = waf_text.split('\n\n')
            
            for para in paragraphs:
                if topic_lower in para.lower():
                    cleaned = para.strip()
                    if len(cleaned) > 50:
                        guidance_sections.append(f"[WAF] {cleaned}")
        
        if guidance_sections:
            result = f"Guidance on '{topic}':\n\n" + "\n\n".join(guidance_sections[:20])
            print(f"   ✅ Found {len(guidance_sections)} relevant sections")
            return result
        else:
            print(f"   ⚠️  No specific guidance found for '{topic}'")
            return f"No specific guidance found for '{topic}' in the PDF documents."
    
    def get_summary(self) -> Dict[str, any]:
        """
        Get summary of available knowledge
        
        Returns:
            Dictionary with knowledge base statistics
        """
        summary = {
            "caf_available": self.caf_pdf.exists(),
            "waf_available": self.waf_pdf.exists(),
            "pdf_directory": str(self.pdf_dir)
        }
        
        if self.caf_pdf.exists():
            caf_text = self.extract_pdf_text(self.caf_pdf)
            summary["caf_size"] = len(caf_text)
            summary["caf_pages"] = caf_text.count('\x0c')  # Form feed character indicates page break
        
        if self.waf_pdf.exists():
            waf_text = self.extract_pdf_text(self.waf_pdf)
            summary["waf_size"] = len(waf_text)
            summary["waf_pages"] = waf_text.count('\x0c')
        
        return summary

"""
Complete Pipeline for QA Dataset Generation
End-to-end pipeline from PDFs to QA pairs.
"""

import json
import os
from typing import List, Dict, Optional
from .extractors import DocumentExtractor
from .processors import TextPreprocessor
from .generators import GroqGenerator
from .analyzers import EntityTracker, RelationshipMapper, ConceptAggregator
from .generators.cross_context_generator import CrossContextQuestionGenerator
from .generators.aggregative_generator import AggregativeQuestionGenerator
from .utils.question_organizer import QuestionOrganizer
from .utils.duplicate_detector import DuplicateDetector
from .utils.topic_extractor import TopicExtractor
from .utils.coverage_analyzer import CoverageAnalyzer
from .utils.coverage_evaluator import CoverageEvaluator


class QADatasetPipeline:
    """Complete pipeline from documents to QA pairs."""
    
    def __init__(
        self,
        groq_api_key: str,
        groq_model: str = "llama-3.1-8b-instant",
        llm_provider: str = "groq",
        **generator_kwargs
    ):
        """
        Initialize the complete pipeline.

        Args:
            groq_api_key: API key for the selected LLM provider
            groq_model: Model id (name kept for backward compatibility)
            llm_provider: groq | openai | gemini
            **generator_kwargs: Additional arguments for GroqGenerator
        """
        self.document_extractor = DocumentExtractor()
        self.preprocessor = TextPreprocessor()
        self.generator = GroqGenerator(
            api_key=groq_api_key,
            model=groq_model,
            llm_provider=llm_provider,
            **generator_kwargs
        )
    
    def process_pdfs(
        self,
        pdf_paths: List[str],
        output_contexts_file: Optional[str] = None
    ) -> List[Dict]:
        """
        Process PDFs into contexts.
        
        Args:
            pdf_paths: List of PDF file paths
            output_contexts_file: Optional file to save contexts
        
        Returns:
            List of context dictionaries
        """
        print("\n" + "="*60)
        print("PDF PROCESSING PIPELINE")
        print("="*60)
        
        # Extract text from PDFs
        print("\n[*] Step 1: Extracting text from PDFs...")
        extracted_texts = {}
        
        for pdf_path in pdf_paths:
            if not os.path.exists(pdf_path):
                print(f"[!] PDF not found: {pdf_path}")
                continue
            
            filename = os.path.basename(pdf_path)
            print(f"[*] Extracting from {filename}...")
            text = self.document_extractor.extract_from_file(pdf_path)
            
            if text:
                extracted_texts[filename] = text
                print(f"[✓] Extracted {len(text)} characters")
            else:
                print(f"[!] Failed to extract from {filename}")
        
        if not extracted_texts:
            print("[!] No text extracted from PDFs")
            return []
        
        # Preprocess texts into contexts
        print(f"\n[*] Step 2: Preprocessing {len(extracted_texts)} files into contexts...")
        contexts = self.preprocessor.process_multiple_texts(extracted_texts)
        
        print(f"[✓] Generated {len(contexts)} contexts")
        
        # Save contexts if file specified
        if output_contexts_file:
            os.makedirs(os.path.dirname(output_contexts_file) if os.path.dirname(output_contexts_file) else ".", exist_ok=True)
            with open(output_contexts_file, "w", encoding="utf-8") as f:
                json.dump(contexts, f, indent=2, ensure_ascii=False)
            print(f"[✓] Saved contexts to {output_contexts_file}")
        
        return contexts
    
    def process_pdf_directory(
        self,
        pdf_dir: str,
        output_contexts_file: Optional[str] = None,
        save_extracted_text: bool = False,
        output_text_dir: Optional[str] = None
    ) -> List[Dict]:
        """
        Process all PDFs in a directory.
        
        Args:
            pdf_dir: Directory containing PDF files
            output_contexts_file: Optional file to save contexts
            save_extracted_text: Whether to save extracted text to .txt files
            output_text_dir: Directory to save extracted .txt files
        
        Returns:
            List of context dictionaries
        """
        if not os.path.exists(pdf_dir):
            print(f"[!] Directory not found: {pdf_dir}")
            return []
        
        # Extract text from all PDFs
        print("\n" + "="*60)
        print("PDF PROCESSING PIPELINE")
        print("="*60)
        
        print(f"\n[*] Step 1: Extracting text from PDFs in {pdf_dir}...")
        extracted_texts = self.document_extractor.extract_from_directory(
            pdf_dir,
            save_extracted_text=save_extracted_text,
            output_text_dir=output_text_dir
        )
        
        if not extracted_texts:
            print("[!] No text extracted from PDFs")
            return []
        
        # Preprocess texts into contexts
        print(f"\n[*] Step 2: Preprocessing {len(extracted_texts)} files into contexts...")
        contexts = self.preprocessor.process_multiple_texts(extracted_texts)
        
        print(f"[✓] Generated {len(contexts)} contexts")
        
        # Save contexts if file specified
        if output_contexts_file:
            os.makedirs(os.path.dirname(output_contexts_file) if os.path.dirname(output_contexts_file) else ".", exist_ok=True)
            with open(output_contexts_file, "w", encoding="utf-8") as f:
                json.dump(contexts, f, indent=2, ensure_ascii=False)
            print(f"[✓] Saved contexts to {output_contexts_file}")
        
        return contexts

    def _enrich_result_with_dashboard_metadata(
        self,
        pdf_paths: List[str],
        contexts: List[Dict],
        result: Dict,
        target_total: Optional[int] = None,
    ) -> None:
        """
        Add coverage, evaluation, evaluation_metrics, and categorization so the
        web Results / Topic coverage / Evaluation metrics pages work for the
        traditional (single-call Groq) pipeline — same signals as document-level.
        Mutates result['metadata'] in place.
        """
        qa_pairs = result.get("data") or []
        if not qa_pairs:
            return
        md = result.setdefault("metadata", {})

        print("\n" + "=" * 60)
        print("TRADITIONAL PIPELINE — Topic coverage & evaluation metrics")
        print("=" * 60)

        topic_extractor = TopicExtractor(max_topics=12)
        topics = topic_extractor.extract_from_documents(
            pdf_paths=list(pdf_paths),
            contexts=contexts,
            entity_tracking=None,
            concept_aggregation=None,
        )

        if not topics:
            print(
                "\n[!] No topic phrases from headings/TF-IDF; "
                "coverage will use 0 identified topics until content yields phrases."
            )

        print("\n[*] Analyzing topic coverage...")
        coverage_analyzer = CoverageAnalyzer()
        coverage_result = coverage_analyzer.analyze_coverage(
            topics=topics or [],
            qa_pairs=qa_pairs,
            similarity_threshold=0.3,
        )
        coverage_metadata = {
            "topics_identified": coverage_result["topics_identified"],
            "topics_covered": coverage_result["topics_covered"],
            "coverage_percentage": coverage_result["coverage_percentage"],
            "topic_distribution": coverage_result["topic_distribution"],
            "missing_topics": coverage_result["missing_topics"],
            "total_questions": coverage_result.get("total_questions", len(qa_pairs)),
            "avg_questions_per_topic": coverage_result.get("avg_questions_per_topic", 0),
        }
        print(
            f"  [✓] Coverage: {coverage_result['topics_covered']}/"
            f"{coverage_result['topics_identified']} topics "
            f"({coverage_result['coverage_percentage']}%)"
        )
        print("\n[*] Evaluating coverage quality...")
        evaluator = CoverageEvaluator()
        evaluation_metadata = evaluator.evaluate_coverage(
            coverage_result,
            target_total=target_total,
        )
        print(
            f"  [✓] Coverage status: {evaluation_metadata['coverage_status'].upper()} "
            f"(quality score: {evaluation_metadata['quality_score']:.2f})"
        )

        print("\n[*] Organizing questions for metrics (type / complexity / similarity)...")
        organizer = QuestionOrganizer()
        organized = organizer.organize_questions(
            qa_pairs,
            sort_by_similarity=True,
            group_similar=True,
        )
        by_type = organized.get("by_type", {})
        by_complexity = organized.get("by_complexity", {})
        type_counts = {k: len(v) for k, v in by_type.items()}
        complexity_counts = {k: len(v) for k, v in by_complexity.items()}
        similarity_group_count = len(organized.get("by_similarity", []))
        categorization_metadata = {
            "by_type": type_counts,
            "by_complexity": complexity_counts,
            "similarity_groups": similarity_group_count,
        }
        print(f"  [✓] Types: {type_counts}, complexity: {complexity_counts}")

        evaluation_metrics: Dict = {}
        quality_scores = [
            qa.get("quality_score", 0)
            for qa in qa_pairs
            if isinstance(qa.get("quality_score"), (int, float))
        ]
        if quality_scores:
            evaluation_metrics["quality_score"] = {
                "min": round(min(quality_scores), 3),
                "max": round(max(quality_scores), 3),
                "avg": round(sum(quality_scores) / len(quality_scores), 3),
                "median": round(sorted(quality_scores)[len(quality_scores) // 2], 3),
                "distribution": {
                    "excellent": sum(1 for s in quality_scores if s >= 0.8),
                    "good": sum(1 for s in quality_scores if 0.6 <= s < 0.8),
                    "fair": sum(1 for s in quality_scores if 0.4 <= s < 0.6),
                    "poor": sum(1 for s in quality_scores if s < 0.4),
                },
            }

        generation_methods: Dict[str, int] = {}
        for qa in qa_pairs:
            method = qa.get("generation_method") or "single_context"
            generation_methods[method] = generation_methods.get(method, 0) + 1
        evaluation_metrics["generation_methods"] = generation_methods
        n = len(qa_pairs)
        evaluation_metrics["cross_context_usage"] = {
            "total_questions": n,
            "single_context": generation_methods.get("single_context", 0),
            "cross_context": generation_methods.get("cross_context", 0),
            "aggregative": generation_methods.get("aggregative", 0),
            "document_level_percentage": round(
                (
                    (
                        generation_methods.get("cross_context", 0)
                        + generation_methods.get("aggregative", 0)
                    )
                    / n
                    * 100
                )
                if n
                else 0,
                2,
            ),
        }

        md["categorization"] = categorization_metadata
        md["coverage"] = coverage_metadata
        md["evaluation"] = evaluation_metadata
        if evaluation_metrics:
            md["evaluation_metrics"] = evaluation_metrics

        md["pipeline_mode"] = "traditional"
    
    def generate_qa_from_pdfs(
        self,
        pdf_paths: List[str],
        qa_pairs_per_context: Optional[int] = None,
        target_total: Optional[int] = None,
        output_qa_file: Optional[str] = None,
        save_contexts: bool = False,
        contexts_file: Optional[str] = None,
        use_dynamic_qa_count: bool = True
    ) -> Dict:
        """
        Complete pipeline: PDFs → Contexts → QA Pairs.
        
        Args:
            pdf_paths: List of PDF file paths
            qa_pairs_per_context: Number of QA pairs per context (ignored if use_dynamic_qa_count=True)
            target_total: Target total number of QA pairs
            output_qa_file: File to save QA pairs
            save_contexts: Whether to save contexts file
            contexts_file: File path to save contexts (if save_contexts=True)
            use_dynamic_qa_count: If True, dynamically calculate QA pairs per context
        
        Returns:
            Dictionary with QA pairs and metadata
        """
        # Step 1: Process PDFs into contexts
        contexts = self.process_pdfs(
            pdf_paths=pdf_paths,
            output_contexts_file=contexts_file if save_contexts else None
        )
        
        if not contexts:
            return {"metadata": {"error": "No contexts generated"}, "data": []}
        
        # Step 2: Generate QA pairs from contexts
        print(f"\n[*] Step 3: Generating QA pairs from {len(contexts)} contexts...")
        result = self.generator.generate(
            contexts=contexts,
            qa_pairs_per_context=qa_pairs_per_context,
            target_total=target_total,
            output_file=output_qa_file,
            use_dynamic_qa_count=use_dynamic_qa_count
        )
        self._enrich_result_with_dashboard_metadata(
            pdf_paths=pdf_paths,
            contexts=contexts,
            result=result,
            target_total=target_total,
        )
        return result
    
    def generate_qa_from_pdf_directory(
        self,
        pdf_dir: str,
        qa_pairs_per_context: Optional[int] = None,
        target_total: Optional[int] = None,
        output_qa_file: Optional[str] = None,
        save_contexts: bool = False,
        contexts_file: Optional[str] = None,
        save_extracted_text: bool = False,
        output_text_dir: Optional[str] = None,
        use_dynamic_qa_count: bool = True
    ) -> Dict:
        """
        Complete pipeline: PDF Directory → Contexts → QA Pairs.
        
        Args:
            pdf_dir: Directory containing PDF files
            qa_pairs_per_context: Number of QA pairs per context (ignored if use_dynamic_qa_count=True)
            target_total: Target total number of QA pairs
            output_qa_file: File to save QA pairs
            save_contexts: Whether to save contexts file
            contexts_file: File path to save contexts (if save_contexts=True)
            save_extracted_text: Whether to save extracted text to .txt files
            output_text_dir: Directory to save extracted .txt files
            use_dynamic_qa_count: If True, dynamically calculate QA pairs per context
        
        Returns:
            Dictionary with QA pairs and metadata
        """
        # Step 1: Process PDFs into contexts
        contexts = self.process_pdf_directory(
            pdf_dir=pdf_dir,
            output_contexts_file=contexts_file if save_contexts else None,
            save_extracted_text=save_extracted_text,
            output_text_dir=output_text_dir
        )
        
        if not contexts:
            return {"metadata": {"error": "No contexts generated"}, "data": []}
        
        # Step 2: Generate QA pairs from contexts
        print(f"\n[*] Step 3: Generating QA pairs from {len(contexts)} contexts...")
        result = self.generator.generate(
            contexts=contexts,
            qa_pairs_per_context=qa_pairs_per_context,
            target_total=target_total,
            output_file=output_qa_file,
            use_dynamic_qa_count=use_dynamic_qa_count
        )
        dir_paths = [
            os.path.join(pdf_dir, f)
            for f in sorted(os.listdir(pdf_dir))
            if os.path.isfile(os.path.join(pdf_dir, f))
        ]
        pdf_paths_for_topics = [p for p in dir_paths if p.lower().endswith(".pdf")]
        self._enrich_result_with_dashboard_metadata(
            pdf_paths=pdf_paths_for_topics or dir_paths,
            contexts=contexts,
            result=result,
            target_total=target_total,
        )
        return result
    
    def generate_qa_document_level(
        self,
        pdf_paths: List[str],
        target_total: Optional[int] = None,
        output_qa_file: Optional[str] = None,
        answer_style: str = "short",
        persona: str = "default",
        genre: str = "general",
        audience: str = "intermediate",
        enable_cross_context: bool = True,
        enable_aggregative: bool = True,
        enable_single_context: bool = True,
        organize_questions: bool = True,
        contexts: Optional[List[Dict]] = None,
        **kwargs
    ) -> Dict:
        """
        Document-level QA generation: Analyzes entire document, tracks entities,
        and generates intelligent cross-context questions.
        
        Args:
            pdf_paths: List of PDF file paths
            target_total: Target total number of QA pairs
            output_qa_file: File to save QA pairs
            answer_style: Answer style - "short", "long", "list", or "paragraph"
            enable_cross_context: Enable cross-context question generation
            enable_aggregative: Enable aggregative question generation
            enable_single_context: Enable traditional single-context questions
            organize_questions: Organize questions by type, complexity, similarity
            **kwargs: Additional arguments
            
        Returns:
            Dictionary with QA pairs and metadata
        """
        print("\n" + "="*60)
        print("DOCUMENT-LEVEL QA GENERATION PIPELINE")
        print("="*60)
        
        # Step 1: Process documents into contexts (or reuse shared contexts from combined mode)
        if contexts is not None:
            print("\n[*] Step 1: Using shared precomputed contexts (skipped disk extraction)")
            contexts = list(contexts)
        else:
            print("\n[*] Step 1: Processing documents into contexts...")
            contexts = self.process_pdfs(pdf_paths=pdf_paths)
        
        if not contexts:
            return {"metadata": {"error": "No contexts generated"}, "data": []}
        
        print(f"[✓] {len(contexts)} contexts ready")
        
        # Step 2: Document Analysis
        print("\n[*] Step 2: Analyzing document (entity tracking, relationship mapping)...")
        
        # Initialize analyzers
        entity_tracker = EntityTracker()
        relationship_mapper = RelationshipMapper()
        concept_aggregator = ConceptAggregator()
        
        # Track entities
        print("  [*] Tracking entities across document...")
        entity_tracking = entity_tracker.track_entities_across_contexts(contexts)
        print(f"  [✓] Tracked entities: {len(entity_tracking['entity_database'])} unique entities")
        
        # Map relationships
        print("  [*] Mapping relationships between contexts...")
        relationship_map = relationship_mapper.map_relationships(contexts)
        print(f"  [✓] Found {len(relationship_map['related_groups'])} related context groups")
        
        # Aggregate concepts
        print("  [*] Aggregating concepts...")
        concept_aggregation = concept_aggregator.aggregate_concepts(
            entity_tracking, 
            contexts
        )
        print(f"  [✓] Created {len(concept_aggregation['concept_clusters'])} concept clusters")
        
        # Step 2.5: Extract topics from document
        print("\n[*] Step 2.5: Extracting major topics from document...")
        topic_extractor = TopicExtractor(max_topics=12)
        topics = topic_extractor.extract_from_documents(
            pdf_paths=pdf_paths,
            contexts=contexts,
            entity_tracking=entity_tracking,
            concept_aggregation=concept_aggregation
        )
        print(f"[✓] Extracted {len(topics)} major topics")
        
        # Step 3: Generate Questions
        print("\n[*] Step 3: Generating questions...")
        all_qa_pairs = []
        
        # Initialize generators
        cross_context_gen = CrossContextQuestionGenerator(
            api_key=self.generator.api_key,
            model=self.generator.model
        )
        aggregative_gen = AggregativeQuestionGenerator(
            api_key=self.generator.api_key,
            model=self.generator.model
        )
        
        # Set persona, genre, and audience for generators
        cross_context_gen.persona = persona
        cross_context_gen.genre = genre
        cross_context_gen.audience = audience
        aggregative_gen.persona = persona
        aggregative_gen.genre = genre
        aggregative_gen.audience = audience
        
        # Initialize quality scorer for cross-context and aggregative questions
        # Reuse the generator's answer verifier to avoid loading model twice
        quality_scorer = self.generator.quality_scorer
        answer_verifier = self.generator.answer_verifier
        
        # Generate single-context questions (traditional)
        if enable_single_context:
            print("  [*] Generating single-context questions...")
            # Update generator with answer style, persona, genre, and audience
            self.generator.answer_style = answer_style
            self.generator.persona = persona
            self.generator.genre = genre
            self.generator.audience = audience
            single_context_result = self.generator.generate(
                contexts=contexts,
                target_total=target_total // 2 if target_total else None,
                use_dynamic_qa_count=True
            )
            single_qa_pairs = single_context_result.get("data", [])
            for qa in single_qa_pairs:
                qa["type"] = "factual"
                qa["answer_style"] = answer_style
                qa["generation_method"] = "single_context"  # Track generation method
            all_qa_pairs.extend(single_qa_pairs)
            print(f"  [✓] Generated {len(single_qa_pairs)} single-context questions")
        
        # Generate cross-context questions
        if enable_cross_context:
            print("  [*] Generating cross-context questions...")
            cross_qa_pairs = []
            
            # Calculate dynamic limits based on target_total
            # If target_total is set, process ALL available chains/groups until we reach target
            # Otherwise, use default limits to prevent excessive generation
            all_transitive_chains = relationship_map.get("transitive_chains", [])
            all_related_groups = relationship_map.get("related_groups", [])
            
            if target_total:
                # Process all available chains/groups until target is reached
                max_chains = len(all_transitive_chains)
                max_groups = len(all_related_groups)
            else:
                # Use default limits when no target is set
                max_chains = min(10, len(all_transitive_chains))
                max_groups = min(5, len(all_related_groups))
            
            # Generate from transitive chains
            transitive_chains = all_transitive_chains[:max_chains]
            for chain in transitive_chains:
                # Check if we've reached target
                if target_total and len(all_qa_pairs) + len(cross_qa_pairs) >= target_total:
                    break
                    
                chain_contexts = [
                    ctx for ctx in contexts 
                    if ctx.get("id") in chain["chain"]
                ]
                if len(chain_contexts) >= 2:
                    qa = cross_context_gen.generate_inferential_question(
                        chain_contexts,
                        chain.get("relationship"),
                        answer_style
                    )
                    if qa:
                        # Calculate quality score
                        combined_context = qa.get("context", "")
                        question = qa.get("question", "")
                        answer = qa.get("answer", "")
                        if combined_context and question and answer:
                            is_valid, verification_score = answer_verifier.verify(question, answer, combined_context)
                            quality_score = quality_scorer.score(question, answer, combined_context, verification_score)
                            qa["quality_score"] = round(quality_score, 3)
                        else:
                            qa["quality_score"] = 0.5  # Default if calculation fails
                        qa["generation_method"] = "cross_context"  # Track generation method
                        cross_qa_pairs.append(qa)
            
            # Generate comparative questions from related groups
            related_groups = all_related_groups[:max_groups]
            for group in related_groups:
                # Check if we've reached target
                if target_total and len(all_qa_pairs) + len(cross_qa_pairs) >= target_total:
                    break
                    
                group_contexts = [
                    ctx for ctx in contexts 
                    if ctx.get("id") in group
                ]
                if len(group_contexts) >= 2:
                    qa = cross_context_gen.generate_comparative_question(
                        group_contexts,
                        None,
                        answer_style
                    )
                    if qa:
                        # Post-process answer based on style (only if short, don't truncate long answers)
                        if answer_style == "short":
                            qa["answer"] = cross_context_gen._make_answer_short(qa.get("answer", ""))
                        
                        # Calculate quality score
                        combined_context = qa.get("context", "")
                        question = qa.get("question", "")
                        answer = qa.get("answer", "")
                        if combined_context and question and answer:
                            is_valid, verification_score = answer_verifier.verify(question, answer, combined_context)
                            quality_score = quality_scorer.score(question, answer, combined_context, verification_score)
                            qa["quality_score"] = round(quality_score, 3)
                        else:
                            qa["quality_score"] = 0.5  # Default if calculation fails
                        qa["generation_method"] = "cross_context"  # Track generation method
                        cross_qa_pairs.append(qa)
            
            all_qa_pairs.extend(cross_qa_pairs)
            print(f"  [✓] Generated {len(cross_qa_pairs)} cross-context questions")
        
        # Generate aggregative questions
        if enable_aggregative:
            print("  [*] Generating aggregative questions...")
            aggregative_qa_pairs = []
            
            # Calculate dynamic limits based on target_total
            if target_total:
                # Process more entities/contexts to reach target
                # Calculate how many we need based on remaining target
                remaining_target = target_total - len(all_qa_pairs)
                if remaining_target > 0:
                    # More aggressive limits when target is set
                    max_entities_per_type = min(20, max(10, remaining_target // 2))  # Process more entities
                    max_contexts_per_entity = min(5, max(3, remaining_target // 10))  # Process more contexts per entity
                else:
                    max_entities_per_type = 5
                    max_contexts_per_entity = 2
            else:
                # Use default limits when no target is set
                max_entities_per_type = 5
                max_contexts_per_entity = 2
            
            # Generate from entity clusters
            entity_clusters = entity_tracking.get("entity_clusters", {})
            for entity_type, entities in entity_clusters.items():
                # Check if we've reached target
                if target_total and len(all_qa_pairs) + len(aggregative_qa_pairs) >= target_total:
                    break
                    
                if len(entities) >= 2:
                    # Get contexts where these entities appear
                    entity_contexts = []
                    entities_to_process = entities[:max_entities_per_type]
                    for entity in entities_to_process:
                        # Check if we've reached target
                        if target_total and len(all_qa_pairs) + len(aggregative_qa_pairs) >= target_total:
                            break
                            
                        entity_key = entity.lower()
                        if entity_key in entity_tracking.get("entity_database", {}):
                            mentions = entity_tracking["entity_database"][entity_key].get("mentions", [])
                            for mention in mentions[:max_contexts_per_entity]:
                                ctx = next(
                                    (c for c in contexts if c.get("id") == mention["context_id"]),
                                    None
                                )
                                if ctx and ctx not in entity_contexts:
                                    entity_contexts.append(ctx)
                    
                    if entity_contexts:
                        qa = aggregative_gen.generate_entity_aggregation_question(
                            entity_type,
                            entities_to_process,
                            entity_contexts,
                            answer_style
                        )
                        if qa:
                            # Calculate quality score
                            combined_context = qa.get("context", "")
                            question = qa.get("question", "")
                            answer = qa.get("answer", "")
                            if combined_context and question and answer:
                                is_valid, verification_score = answer_verifier.verify(question, answer, combined_context)
                                quality_score = quality_scorer.score(question, answer, combined_context, verification_score)
                                qa["quality_score"] = round(quality_score, 3)
                            else:
                                qa["quality_score"] = 0.5  # Default if calculation fails
                            qa["generation_method"] = "aggregative"  # Track generation method
                            aggregative_qa_pairs.append(qa)
            
            all_qa_pairs.extend(aggregative_qa_pairs)
            print(f"  [✓] Generated {len(aggregative_qa_pairs)} aggregative questions")
        
        # Step 4: Organize Questions
        categorization_metadata = None
        if organize_questions and all_qa_pairs:
            print("\n[*] Step 4: Organizing questions...")
            organizer = QuestionOrganizer()
            organized = organizer.organize_questions(
                all_qa_pairs,
                sort_by_similarity=True,
                group_similar=True
            )
            all_qa_pairs = organized.get("organized", all_qa_pairs)
            
            # Extract categorization metadata
            by_type = organized.get("by_type", {})
            by_complexity = organized.get("by_complexity", {})
            by_similarity = organized.get("by_similarity", [])
            
            # Count questions by type and complexity
            type_counts = {k: len(v) for k, v in by_type.items()}
            complexity_counts = {k: len(v) for k, v in by_complexity.items()}
            similarity_group_count = len(by_similarity)
            
            categorization_metadata = {
                "by_type": type_counts,
                "by_complexity": complexity_counts,
                "similarity_groups": similarity_group_count
            }
            
            print(f"  [✓] Organized {len(all_qa_pairs)} questions")
            print(f"  [✓] Type distribution: {type_counts}")
            print(f"  [✓] Complexity distribution: {complexity_counts}")
            print(f"  [✓] Similarity groups: {similarity_group_count}")
        
        # Limit to target_total if specified
        if target_total and len(all_qa_pairs) > target_total:
            all_qa_pairs = all_qa_pairs[:target_total]
        
        # Step 5: Analyze coverage
        coverage_metadata = None
        evaluation_metadata = None
        if topics and all_qa_pairs:
            print("\n[*] Step 5: Analyzing topic coverage...")
            coverage_analyzer = CoverageAnalyzer()
            coverage_result = coverage_analyzer.analyze_coverage(
                topics=topics,
                qa_pairs=all_qa_pairs,
                similarity_threshold=0.3  # Lower threshold for better mapping
            )
            coverage_metadata = {
                "topics_identified": coverage_result["topics_identified"],
                "topics_covered": coverage_result["topics_covered"],
                "coverage_percentage": coverage_result["coverage_percentage"],
                "topic_distribution": coverage_result["topic_distribution"],
                "missing_topics": coverage_result["missing_topics"],
                "total_questions": coverage_result.get("total_questions", len(all_qa_pairs)),
                "avg_questions_per_topic": coverage_result.get("avg_questions_per_topic", 0)
            }
            print(f"  [✓] Coverage: {coverage_result['topics_covered']}/{coverage_result['topics_identified']} topics ({coverage_result['coverage_percentage']}%)")
            print(f"  [ℹ] Total questions: {coverage_result.get('total_questions', len(all_qa_pairs))}, Avg per topic: {coverage_result.get('avg_questions_per_topic', 0):.1f}")
            
            # Step 5.5: Evaluate coverage quality
            print("\n[*] Step 5.5: Evaluating coverage quality...")
            evaluator = CoverageEvaluator()
            evaluation_result = evaluator.evaluate_coverage(
                coverage_result,
                target_total=target_total
            )
            evaluation_metadata = evaluation_result
            print(f"  [✓] Coverage Status: {evaluation_result['coverage_status'].upper()} (Quality Score: {evaluation_result['quality_score']:.2f})")
            if evaluation_result['warnings']:
                for warning in evaluation_result['warnings']:
                    print(f"  [!] Warning: {warning}")
            if evaluation_result['recommendations']:
                for rec in evaluation_result['recommendations']:
                    print(f"  [💡] Recommendation: {rec}")
        
        # Step 6: Calculate evaluation metrics
        evaluation_metrics = {}
        if all_qa_pairs:
            # Quality score statistics
            quality_scores = [qa.get("quality_score", 0) for qa in all_qa_pairs if isinstance(qa.get("quality_score"), (int, float))]
            if quality_scores:
                evaluation_metrics["quality_score"] = {
                    "min": round(min(quality_scores), 3),
                    "max": round(max(quality_scores), 3),
                    "avg": round(sum(quality_scores) / len(quality_scores), 3),
                    "median": round(sorted(quality_scores)[len(quality_scores) // 2], 3),
                    "distribution": {
                        "excellent": sum(1 for s in quality_scores if s >= 0.8),
                        "good": sum(1 for s in quality_scores if 0.6 <= s < 0.8),
                        "fair": sum(1 for s in quality_scores if 0.4 <= s < 0.6),
                        "poor": sum(1 for s in quality_scores if s < 0.4)
                    }
                }
            
            # Generation method distribution (cross-context verification)
            generation_methods = {}
            for qa in all_qa_pairs:
                method = qa.get("generation_method", "unknown")
                generation_methods[method] = generation_methods.get(method, 0) + 1
            
            evaluation_metrics["generation_methods"] = generation_methods
            evaluation_metrics["cross_context_usage"] = {
                "total_questions": len(all_qa_pairs),
                "single_context": generation_methods.get("single_context", 0),
                "cross_context": generation_methods.get("cross_context", 0),
                "aggregative": generation_methods.get("aggregative", 0),
                "document_level_percentage": round(
                    ((generation_methods.get("cross_context", 0) + generation_methods.get("aggregative", 0)) / len(all_qa_pairs) * 100) if all_qa_pairs else 0,
                    2
                )
            }
        
        # Step 7: Save results
        metadata = {
            "total_pairs": len(all_qa_pairs),
            "answer_style": answer_style,
            "persona": persona,
            "genre": genre,
            "audience": audience,
            "cross_context_enabled": enable_cross_context,
            "aggregative_enabled": enable_aggregative,
            "single_context_enabled": enable_single_context
        }
        
        if categorization_metadata:
            metadata["categorization"] = categorization_metadata
        
        if coverage_metadata:
            metadata["coverage"] = coverage_metadata
        
        if evaluation_metadata:
            metadata["evaluation"] = evaluation_metadata
        
        if evaluation_metrics:
            metadata["evaluation_metrics"] = evaluation_metrics
        
        if output_qa_file:
            os.makedirs(os.path.dirname(output_qa_file) if os.path.dirname(output_qa_file) else ".", exist_ok=True)
            with open(output_qa_file, "w", encoding="utf-8") as f:
                json.dump({
                    "metadata": metadata,
                    "data": all_qa_pairs
                }, f, indent=2, ensure_ascii=False)
            print(f"\n[✓] Saved {len(all_qa_pairs)} QA pairs to {output_qa_file}")
        
        return {
            "metadata": metadata,
            "data": all_qa_pairs
        }
    
    def generate_qa_enhanced_embedding(
        self,
        pdf_paths: List[str],
        target_total: Optional[int] = None,
        output_qa_file: Optional[str] = None,
        answer_style: str = "short",
        persona: str = "default",
        genre: str = "general",
        audience: str = "intermediate",
        enable_entity_tracking: bool = True,
        enable_image_questions: bool = False,
        organize_questions: bool = True,
        embedding_top_k: int = 3,
        embedding_similarity_threshold: float = 0.7,
        contexts: Optional[List[Dict]] = None,
        **kwargs
    ) -> Dict:
        """
        Enhanced embedding-based QA generation: Uses vector database for dynamic
        context retrieval, with entity tracking and optional image processing.
        
        Args:
            pdf_paths: List of PDF file paths
            target_total: Target total number of QA pairs
            output_qa_file: File to save QA pairs
            answer_style: Answer style - "short", "long", "list", or "paragraph"
            enable_entity_tracking: Enable entity tracking across contexts
            enable_image_questions: Enable image-based question generation
            organize_questions: Organize questions by type, complexity, similarity
            embedding_top_k: Number of similar chunks to retrieve
            embedding_similarity_threshold: Minimum similarity for retrieval
            **kwargs: Additional arguments
            
        Returns:
            Dictionary with QA pairs and metadata
        """
        print("\n" + "="*60)
        print("ENHANCED EMBEDDING-BASED QA GENERATION")
        print("="*60)
        
        # Step 1: Process documents into contexts (or reuse shared contexts from combined mode)
        if contexts is not None:
            print("\n[*] Step 1: Using shared precomputed contexts (skipped disk extraction)")
            contexts = list(contexts)
        else:
            print("\n[*] Step 1: Processing documents into contexts...")
            contexts = self.process_pdfs(pdf_paths=pdf_paths)
        
        if not contexts:
            return {"metadata": {"error": "No contexts generated"}, "data": []}
        
        print(f"[✓] {len(contexts)} contexts ready")
        
        # Step 2: Entity Tracking (if enabled)
        entity_tracking = None
        if enable_entity_tracking:
            print("\n[*] Step 2: Tracking entities across document...")
            from .analyzers import EntityTracker
            entity_tracker = EntityTracker()
            entity_tracking = entity_tracker.track_entities_across_contexts(contexts)
            print(f"  [✓] Tracked {len(entity_tracking['entity_database'])} unique entities")
            print(f"  [✓] Found {len(entity_tracking['entity_clusters'])} entity types")
        
        # Step 2.5: Extract topics from document
        print("\n[*] Step 2.5: Extracting major topics from document...")
        topic_extractor = TopicExtractor(max_topics=12)
        concept_aggregation = None
        if enable_entity_tracking and entity_tracking:
            # Try to get concept aggregation if available
            try:
                from .analyzers import ConceptAggregator
                concept_aggregator = ConceptAggregator()
                concept_aggregation = concept_aggregator.aggregate_concepts(entity_tracking, contexts)
            except:
                concept_aggregation = None
        topics = topic_extractor.extract_from_documents(
            pdf_paths=pdf_paths,
            contexts=contexts,
            entity_tracking=entity_tracking,
            concept_aggregation=concept_aggregation
        )
        print(f"[✓] Extracted {len(topics)} major topics")
        
        # Step 3: Generate QA pairs using embedding-based retrieval
        print("\n[*] Step 3: Generating QA pairs with embedding-based context retrieval...")
        
        # Update generator with answer style, persona, genre, audience, and embedding retrieval
        self.generator.answer_style = answer_style
        self.generator.persona = persona
        self.generator.genre = genre
        self.generator.audience = audience
        self.generator.use_embedding_retrieval = True
        self.generator.embedding_top_k = embedding_top_k
        self.generator.embedding_similarity_threshold = embedding_similarity_threshold
        
        result = self.generator.generate(
            contexts=contexts,
            target_total=target_total,
            output_file=None,  # We'll save manually
            use_dynamic_qa_count=True,
            use_embedding_retrieval=True
        )
        
        qa_pairs = result.get("data", [])
        
        # Mark all as enhanced_embedding generation method
        for qa in qa_pairs:
            qa["generation_method"] = "enhanced_embedding"
        
        # Add entity information to QA pairs if available
        if enable_entity_tracking and entity_tracking:
            print("\n[*] Step 4: Enriching QA pairs with entity information...")
            for qa in qa_pairs:
                context_id = qa.get("context_id", qa.get("id"))
                if context_id is not None:
                    entities = entity_tracking.get("context_entities", {}).get(context_id, [])
                    if entities:
                        qa["entities"] = entities
        
        # Step 5: Organize Questions
        categorization_metadata = None
        if organize_questions and qa_pairs:
            print("\n[*] Step 5: Organizing questions...")
            from .utils.question_organizer import QuestionOrganizer
            organizer = QuestionOrganizer()
            organized = organizer.organize_questions(
                qa_pairs,
                sort_by_similarity=True,
                group_similar=True
            )
            qa_pairs = organized.get("organized", qa_pairs)
            
            # Extract categorization metadata
            by_type = organized.get("by_type", {})
            by_complexity = organized.get("by_complexity", {})
            by_similarity = organized.get("by_similarity", [])
            
            # Count questions by type and complexity
            type_counts = {k: len(v) for k, v in by_type.items()}
            complexity_counts = {k: len(v) for k, v in by_complexity.items()}
            similarity_group_count = len(by_similarity)
            
            categorization_metadata = {
                "by_type": type_counts,
                "by_complexity": complexity_counts,
                "similarity_groups": similarity_group_count
            }
            
            print(f"  [✓] Organized {len(qa_pairs)} questions")
            print(f"  [✓] Type distribution: {type_counts}")
            print(f"  [✓] Complexity distribution: {complexity_counts}")
            print(f"  [✓] Similarity groups: {similarity_group_count}")
        
        # Step 6: Analyze coverage
        coverage_metadata = None
        evaluation_metadata = None
        if topics and qa_pairs:
            print("\n[*] Step 6: Analyzing topic coverage...")
            coverage_analyzer = CoverageAnalyzer()
            coverage_result = coverage_analyzer.analyze_coverage(
                topics=topics,
                qa_pairs=qa_pairs,
                similarity_threshold=0.3  # Lower threshold for better mapping
            )
            coverage_metadata = {
                "topics_identified": coverage_result["topics_identified"],
                "topics_covered": coverage_result["topics_covered"],
                "coverage_percentage": coverage_result["coverage_percentage"],
                "topic_distribution": coverage_result["topic_distribution"],
                "missing_topics": coverage_result["missing_topics"],
                "total_questions": coverage_result.get("total_questions", len(qa_pairs)),
                "avg_questions_per_topic": coverage_result.get("avg_questions_per_topic", 0)
            }
            print(f"  [✓] Coverage: {coverage_result['topics_covered']}/{coverage_result['topics_identified']} topics ({coverage_result['coverage_percentage']}%)")
            print(f"  [ℹ] Total questions: {coverage_result.get('total_questions', len(qa_pairs))}, Avg per topic: {coverage_result.get('avg_questions_per_topic', 0):.1f}")
            
            # Step 6.5: Evaluate coverage quality
            print("\n[*] Step 6.5: Evaluating coverage quality...")
            evaluator = CoverageEvaluator()
            evaluation_result = evaluator.evaluate_coverage(
                coverage_result,
                target_total=target_total
            )
            evaluation_metadata = evaluation_result
            print(f"  [✓] Coverage Status: {evaluation_result['coverage_status'].upper()} (Quality Score: {evaluation_result['quality_score']:.2f})")
            if evaluation_result['warnings']:
                for warning in evaluation_result['warnings']:
                    print(f"  [!] Warning: {warning}")
            if evaluation_result['recommendations']:
                for rec in evaluation_result['recommendations']:
                    print(f"  [💡] Recommendation: {rec}")
        
        # Step 7: Calculate evaluation metrics
        evaluation_metrics = {}
        if qa_pairs:
            # Quality score statistics
            quality_scores = [qa.get("quality_score", 0) for qa in qa_pairs if isinstance(qa.get("quality_score"), (int, float))]
            if quality_scores:
                evaluation_metrics["quality_score"] = {
                    "min": round(min(quality_scores), 3),
                    "max": round(max(quality_scores), 3),
                    "avg": round(sum(quality_scores) / len(quality_scores), 3),
                    "median": round(sorted(quality_scores)[len(quality_scores) // 2], 3),
                    "distribution": {
                        "excellent": sum(1 for s in quality_scores if s >= 0.8),
                        "good": sum(1 for s in quality_scores if 0.6 <= s < 0.8),
                        "fair": sum(1 for s in quality_scores if 0.4 <= s < 0.6),
                        "poor": sum(1 for s in quality_scores if s < 0.4)
                    }
                }
            
            # Generation method distribution
            generation_methods = {}
            for qa in qa_pairs:
                method = qa.get("generation_method", "unknown")
                generation_methods[method] = generation_methods.get(method, 0) + 1
            
            evaluation_metrics["generation_methods"] = generation_methods
        
        # Step 8: Save results
        metadata = {
            "total_pairs": len(qa_pairs),
            "answer_style": answer_style,
            "persona": persona,
            "genre": genre,
            "audience": audience,
            "embedding_retrieval": True,
            "entity_tracking": enable_entity_tracking,
            "image_questions": enable_image_questions
        }
        
        if categorization_metadata:
            metadata["categorization"] = categorization_metadata
        
        if coverage_metadata:
            metadata["coverage"] = coverage_metadata
        
        if evaluation_metadata:
            metadata["evaluation"] = evaluation_metadata
        
        if evaluation_metrics:
            metadata["evaluation_metrics"] = evaluation_metrics
        
        if output_qa_file:
            os.makedirs(os.path.dirname(output_qa_file) if os.path.dirname(output_qa_file) else ".", exist_ok=True)
            with open(output_qa_file, "w", encoding="utf-8") as f:
                json.dump({
                    "metadata": metadata,
                    "data": qa_pairs
                }, f, indent=2, ensure_ascii=False)
            print(f"\n[✓] Saved {len(qa_pairs)} QA pairs to {output_qa_file}")
        
        return {
            "metadata": metadata,
            "data": qa_pairs
        }
    
    def generate_qa_combined(
        self,
        pdf_paths: List[str],
        target_total: Optional[int] = None,
        output_qa_file: Optional[str] = None,
        answer_style: str = "short",
        persona: str = "default",
        genre: str = "general",
        audience: str = "intermediate",
        enable_entity_tracking: bool = True,
        enable_cross_context: bool = True,
        enable_aggregative: bool = True,
        enable_single_context: bool = True,
        organize_questions: bool = True,
        embedding_top_k: int = 3,
        embedding_similarity_threshold: float = 0.7,
        **kwargs
    ) -> Dict:
        """
        Combined approach: Runs both Enhanced Embedding and Document-Level approaches,
        merges results, deduplicates, and organizes.
        
        Args:
            pdf_paths: List of PDF file paths
            target_total: Target total number of QA pairs
            output_qa_file: File to save QA pairs
            answer_style: Answer style - "short", "long", "list", or "paragraph"
            enable_entity_tracking: Enable entity tracking across contexts
            enable_cross_context: Enable cross-context question generation
            enable_aggregative: Enable aggregative question generation
            enable_single_context: Enable traditional single-context questions
            organize_questions: Organize questions by type, complexity, similarity
            embedding_top_k: Number of similar chunks to retrieve
            embedding_similarity_threshold: Minimum similarity for retrieval
            **kwargs: Additional arguments
            
        Returns:
            Dictionary with QA pairs and metadata
        """
        print("\n" + "="*60)
        print("COMBINED QA GENERATION (Enhanced Embedding + Document-Level)")
        print("="*60)

        # One extraction for the whole run (was 3× before: enhanced + document-level + step 4)
        print("\n[*] Step 0: Extracting documents once (shared by enhanced, document-level, and coverage)...")
        shared_contexts = self.process_pdfs(pdf_paths=pdf_paths)
        if not shared_contexts:
            return {"metadata": {"error": "No contexts generated"}, "data": []}
        print(f"[✓] {len(shared_contexts)} contexts — reusing for both pipelines (no triple extraction)")
        
        # Calculate target for each approach (split roughly 50/50)
        enhanced_target = target_total // 2 if target_total else None
        doc_level_target = target_total - enhanced_target if target_total and enhanced_target else None
        
        # Step 1: Generate QA pairs using Enhanced Embedding approach
        print("\n[*] Step 1: Generating QA pairs using Enhanced Embedding approach...")
        enhanced_result = self.generate_qa_enhanced_embedding(
            pdf_paths=pdf_paths,
            target_total=enhanced_target,
            output_qa_file=None,  # Don't save intermediate results
            answer_style=answer_style,
            persona=persona,
            genre=genre,
            audience=audience,
            enable_entity_tracking=enable_entity_tracking,
            enable_image_questions=False,
            organize_questions=False,  # Organize at the end
            embedding_top_k=embedding_top_k,
            embedding_similarity_threshold=embedding_similarity_threshold,
            contexts=shared_contexts,
        )
        enhanced_pairs = enhanced_result.get("data", [])
        print(f"[✓] Enhanced Embedding: Generated {len(enhanced_pairs)} QA pairs")
        
        # Step 2: Generate QA pairs using Document-Level approach
        print("\n[*] Step 2: Generating QA pairs using Document-Level approach...")
        doc_level_result = self.generate_qa_document_level(
            pdf_paths=pdf_paths,
            target_total=doc_level_target,
            output_qa_file=None,  # Don't save intermediate results
            answer_style=answer_style,
            persona=persona,
            genre=genre,
            audience=audience,
            enable_cross_context=enable_cross_context,
            enable_aggregative=enable_aggregative,
            enable_single_context=enable_single_context,
            organize_questions=False,  # Organize at the end
            contexts=shared_contexts,
        )
        doc_level_pairs = doc_level_result.get("data", [])
        print(f"[✓] Document-Level: Generated {len(doc_level_pairs)} QA pairs")
        
        # Step 3: Merge and deduplicate
        print("\n[*] Step 3: Merging and deduplicating QA pairs...")
        all_pairs = enhanced_pairs + doc_level_pairs
        
        # Deduplicate based on question similarity
        deduplicator = DuplicateDetector()
        
        unique_pairs = []
        seen_questions = set()
        
        for pair in all_pairs:
            question = pair.get("instruction", pair.get("question", ""))
            question_lower = question.lower().strip()
            
            # Check if we've seen a similar question
            if question_lower in seen_questions:
                continue
            
            # Check semantic similarity with existing questions
            is_duplicate = False
            for seen_q in seen_questions:
                if deduplicator.is_duplicate(question, [seen_q]):
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_pairs.append(pair)
                seen_questions.add(question_lower)
        
        print(f"[✓] After deduplication: {len(unique_pairs)} unique QA pairs")
        
        # Step 4: Extract topics for coverage (reuse same contexts — no third PDF pass)
        print("\n[*] Step 4: Extracting major topics from documents (using shared contexts)...")
        contexts = shared_contexts
        topics = []
        if contexts:
            topic_extractor = TopicExtractor(max_topics=20)
            # Get entity tracking if available
            entity_tracking = None
            concept_aggregation = None
            if enable_entity_tracking:
                try:
                    from .analyzers import EntityTracker, ConceptAggregator
                    entity_tracker = EntityTracker()
                    entity_tracking = entity_tracker.track_entities_across_contexts(contexts)
                    concept_aggregator = ConceptAggregator()
                    concept_aggregation = concept_aggregator.aggregate_concepts(entity_tracking, contexts)
                except:
                    pass
            topics = topic_extractor.extract_from_documents(
                pdf_paths=pdf_paths,
                contexts=contexts,
                entity_tracking=entity_tracking,
                concept_aggregation=concept_aggregation
            )
            print(f"[✓] Extracted {len(topics)} major topics")
        
        # Step 5: Limit to target_total if specified
        if target_total and len(unique_pairs) > target_total:
            # Prioritize: keep high complexity, then medium, then low
            # Also prioritize cross-context and aggregative questions
            def get_priority(pair):
                qa_type = pair.get("type", "factual")
                if qa_type in ["inferential", "aggregative", "comparative"]:
                    return 3
                elif qa_type == "factual":
                    # Check complexity if available
                    complexity = pair.get("complexity", "low")
                    if complexity == "high":
                        return 2
                    elif complexity == "medium":
                        return 1
                    else:
                        return 0
                return 1
            
            unique_pairs.sort(key=get_priority, reverse=True)
            unique_pairs = unique_pairs[:target_total]
            print(f"[✓] Limited to {target_total} QA pairs (prioritized by complexity and type)")
        
        # Step 6: Organize questions
        if organize_questions:
            print("\n[*] Step 4: Organizing questions by type, complexity, and similarity...")
            organizer = QuestionOrganizer()
            organized = organizer.organize_questions(
                unique_pairs,
                sort_by_similarity=True,
                group_similar=True
            )
            unique_pairs = organized.get("organized", unique_pairs)
            categorization_metadata = {
                "by_type": {k: len(v) for k, v in organized.get("by_type", {}).items()},
                "by_complexity": {k: len(v) for k, v in organized.get("by_complexity", {}).items()},
                "similarity_groups": len(organized.get("by_similarity", []))
            }
        else:
            categorization_metadata = None
        
        # Step 7: Analyze coverage
        coverage_metadata = None
        evaluation_metadata = None
        if topics and unique_pairs:
            print("\n[*] Step 7: Analyzing topic coverage...")
            coverage_analyzer = CoverageAnalyzer()
            coverage_result = coverage_analyzer.analyze_coverage(
                topics=topics,
                qa_pairs=unique_pairs,
                similarity_threshold=0.3  # Lower threshold for better mapping
            )
            coverage_metadata = {
                "topics_identified": coverage_result["topics_identified"],
                "topics_covered": coverage_result["topics_covered"],
                "coverage_percentage": coverage_result["coverage_percentage"],
                "topic_distribution": coverage_result["topic_distribution"],
                "missing_topics": coverage_result["missing_topics"],
                "total_questions": coverage_result.get("total_questions", len(unique_pairs)),
                "avg_questions_per_topic": coverage_result.get("avg_questions_per_topic", 0)
            }
            print(f"  [✓] Coverage: {coverage_result['topics_covered']}/{coverage_result['topics_identified']} topics ({coverage_result['coverage_percentage']}%)")
            print(f"  [ℹ] Total questions: {coverage_result.get('total_questions', len(unique_pairs))}, Avg per topic: {coverage_result.get('avg_questions_per_topic', 0):.1f}")
            
            # Step 7.5: Evaluate coverage quality
            print("\n[*] Step 7.5: Evaluating coverage quality...")
            evaluator = CoverageEvaluator()
            evaluation_result = evaluator.evaluate_coverage(
                coverage_result,
                target_total=target_total
            )
            evaluation_metadata = evaluation_result
            print(f"  [✓] Coverage Status: {evaluation_result['coverage_status'].upper()} (Quality Score: {evaluation_result['quality_score']:.2f})")
            if evaluation_result['warnings']:
                for warning in evaluation_result['warnings']:
                    print(f"  [!] Warning: {warning}")
            if evaluation_result['recommendations']:
                for rec in evaluation_result['recommendations']:
                    print(f"  [💡] Recommendation: {rec}")
        
        # Step 8: Calculate evaluation metrics
        evaluation_metrics = {}
        if unique_pairs:
            # Quality score statistics
            quality_scores = [qa.get("quality_score", 0) for qa in unique_pairs if isinstance(qa.get("quality_score"), (int, float))]
            if quality_scores:
                evaluation_metrics["quality_score"] = {
                    "min": round(min(quality_scores), 3),
                    "max": round(max(quality_scores), 3),
                    "avg": round(sum(quality_scores) / len(quality_scores), 3),
                    "median": round(sorted(quality_scores)[len(quality_scores) // 2], 3),
                    "distribution": {
                        "excellent": sum(1 for s in quality_scores if s >= 0.8),
                        "good": sum(1 for s in quality_scores if 0.6 <= s < 0.8),
                        "fair": sum(1 for s in quality_scores if 0.4 <= s < 0.6),
                        "poor": sum(1 for s in quality_scores if s < 0.4)
                    }
                }
            
            # Generation method distribution (cross-context verification)
            generation_methods = {}
            for qa in unique_pairs:
                method = qa.get("generation_method", "unknown")
                generation_methods[method] = generation_methods.get(method, 0) + 1
            
            evaluation_metrics["generation_methods"] = generation_methods
            evaluation_metrics["cross_context_usage"] = {
                "total_questions": len(unique_pairs),
                "single_context": generation_methods.get("single_context", 0),
                "cross_context": generation_methods.get("cross_context", 0),
                "aggregative": generation_methods.get("aggregative", 0),
                "enhanced_embedding": generation_methods.get("enhanced_embedding", 0),
                "document_level_percentage": round(
                    ((generation_methods.get("cross_context", 0) + generation_methods.get("aggregative", 0)) / len(unique_pairs) * 100) if unique_pairs else 0,
                    2
                )
            }
        
        # Prepare metadata
        metadata = {
            "total_pairs": len(unique_pairs),
            "answer_style": answer_style,
            "persona": persona,
            "genre": genre,
            "audience": audience,
            "embedding_retrieval": True,
            "entity_tracking": enable_entity_tracking,
            "cross_context": enable_cross_context,
            "aggregative": enable_aggregative,
            "single_context": enable_single_context,
            "image_questions": False,
            "combined_approach": True,
            "enhanced_embedding_pairs": len(enhanced_pairs),
            "document_level_pairs": len(doc_level_pairs)
        }
        
        if categorization_metadata:
            metadata["categorization"] = categorization_metadata
        
        if coverage_metadata:
            metadata["coverage"] = coverage_metadata
        
        if evaluation_metadata:
            metadata["evaluation"] = evaluation_metadata
        
        if evaluation_metrics:
            metadata["evaluation_metrics"] = evaluation_metrics
        
        # Save to file
        if output_qa_file:
            os.makedirs(os.path.dirname(output_qa_file) if os.path.dirname(output_qa_file) else ".", exist_ok=True)
            with open(output_qa_file, "w", encoding="utf-8") as f:
                json.dump({
                    "metadata": metadata,
                    "data": unique_pairs
                }, f, indent=2, ensure_ascii=False)
            print(f"\n[✓] Saved {len(unique_pairs)} QA pairs to {output_qa_file}")
        
        return {
            "metadata": metadata,
            "data": unique_pairs
        }

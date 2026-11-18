# 🕸️ Dependency Crypt

> A lean, reusable Python graph engine for Directed Acyclic Graphs (DAGs), topological sorting, and critical path analysis—built with **Kiro** for the **Kiroween Hackathon**.

---

## 💀 What is Dependency Crypt?
Dependency Crypt is a lightweight, pure Python core engine (`skeleton/`) designed to solve complex sequencing and dependency problems. Instead of rewriting graph logic for every tool, Dependency Crypt provides a robust, tested mathematical core that powers two completely different real-world applications.

---

## 🗂️ Repository Structure

```text
Dependency-Crypt/
├── .kiro/                 # Kiro specs, steering files, and automation hooks (committed for transparency)
├── skeleton/              # The reusable core Python package (DAG engine, topological sort, CPM)
├── app-one/               # Application 1: The Cursed Curriculum (Course Prerequisite Explorer)
├── app-two/               # Application 2: Frankenstein's Monster Sprint Planner (Task Manager)
├── tests/                 # Unit tests & property-based tests (pytest & hypothesis)
├── LICENSE                # MIT License
└── README.md

<!-- mcp-name: io.github.smarttasksorg/sf-smartcanary - part of the Smart* family -->
<h1 align="center">SmartCanary</h1>
<p align="center"><b>A lattice rigidity weakness-sniffer. A canary, not a break.</b></p>
<p align="center">
  <a href="https://iaiso.org">IAIso &sect;7 &middot; Structural Integrity</a> &middot;
  <a href="https://smarttasks.cloud">SmartTasks.cloud</a>
</p>

---

SmartCanary measures the structural rigidity of a lattice basis and emits a deterministic weakness reading
(`p_struct`) into the IAIso pressure system. It is a **detector**, not an attack: a passing score is **not**
a proof of security, and tamper/well-formedness is **not** a security certification. See `spec/MEASUREMENTS.md`.

```bash
pip install sf-smartcanary
sf-smartcanary --demo
```

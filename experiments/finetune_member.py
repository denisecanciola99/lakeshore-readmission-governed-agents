"""
Fine-tune the federated model for one member (Team 3, Step 3: the member difference that changes a conclusion).

  python experiments/finetune_member.py --member "St. Brigid"

Trains the federation exactly as the charter says (same rounds, aggregation, clipping, privacy), then lets ONE member
train a few more local epochs on its own rows, starting from the shared model. Nothing leaves that member: the
fine-tuned model is that member's own copy. Compares local-only, FedAvg and fine-tuned accuracy on the neutral
evaluation rows for that member, and writes artifacts/finetune_report.json as evidence for the charter decision.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fl import federation as F, model as M  # noqa: E402
from fl.consortium import load_world  # noqa: E402
import config  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--member", required=True)
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--lr", type=float, default=0.05)
    a = ap.parse_args()
    policy = json.load(open(ROOT / "governance" / "federation_policy.json"))
    world = load_world(config.CONSORTIUM)
    names = [c.name for c in world.clients]
    if a.member not in names:
        sys.exit(f"{a.member} is not a member; choose from {names}")
    k = names.index(a.member)
    cfg = F.Config(rounds=policy["rounds"], E=policy["max_local_epochs"], C=1.0, aggregator=policy["aggregation"],
                   clip_norm=policy["max_update_norm"], reject_norm_above=policy.get("reject_update_norm_above"),
                   secagg=policy["secure_aggregation"], dp_noise=policy["dp_noise_multiplier"], verbose=False)
    theta, _ = F.run(world, cfg)
    c = world.clients[k]
    Xt, yt = world.test_for(k)
    local = F.local_only(world)[a.member]
    tuned = M.local_train(np.array(theta, dtype=float).copy(), c.X_train, c.y_train, epochs=a.epochs, lr=a.lr,
                          rng=np.random.default_rng(690))
    acc = {"local_only": M.accuracy(local, Xt, yt), "fedavg": M.accuracy(theta, Xt, yt), "fine_tuned": M.accuracy(tuned, Xt, yt)}
    acc = {key: round(float(v), 4) for key, v in acc.items()}
    loss = round(acc["fedavg"] - acc["local_only"], 4)
    recovered = round(acc["fine_tuned"] - acc["fedavg"], 4)
    limit = policy.get("max_member_loss_vs_local")
    report = {"member": a.member, "charter_version": policy.get("policy_version"), "epochs": a.epochs, "lr": a.lr,
              "accuracy_on_neutral_rows": acc, "fedavg_minus_local": loss, "fine_tuned_minus_fedavg": recovered,
              "fine_tuned_minus_local": round(acc["fine_tuned"] - acc["local_only"], 4),
              "charter_limit_max_member_loss_vs_local": limit}
    (ROOT / "artifacts").mkdir(exist_ok=True)
    json.dump(report, open(ROOT / "artifacts" / "finetune_report.json", "w"), indent=2)
    print(f"Fine-tuning {a.member} ({a.epochs} local epochs from the shared model, lr {a.lr}), neutral rows for this member:")
    print(f"  local only   {acc['local_only']:.3f}")
    print(f"  FedAvg       {acc['fedavg']:.3f}   ({loss:+.3f} vs local only)")
    print(f"  fine-tuned   {acc['fine_tuned']:.3f}   ({recovered:+.3f} vs FedAvg, {report['fine_tuned_minus_local']:+.3f} vs local only)")
    print("  wrote artifacts/finetune_report.json")


if __name__ == "__main__":
    main()

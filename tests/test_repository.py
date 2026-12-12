"""Cycle 2: Tests for WalletRepository and atomic transaction guarantees.

Lead Test Engineer: Student B
Lead Implementation Engineer: Student C

Workflow (TDD Ping-Pong):
1. Student B writes failing tests (RED) in this file using the fixtures in conftest.py.
2. Git commit: `test(cycle2): add tests for repo storage and atomic transfers`
3. Student C pulls changes and writes minimal code in `src/campuspay/repository.py` to make them pass (GREEN).
4. Git commit: `feat(cycle2): implement WalletRepository in-memory store and transfers`
"""

import pytest
from campuspay.exceptions import (
    AccountNotFoundError,
    DuplicateAccountError,
    InsufficientFundsError,
)
from campuspay.wallet import Wallet
from campuspay.repository import WalletRepository


# ==============================================================================
# Task 2.1: Basic Persistence Tests (Student B)
# ==============================================================================

def test_add_and_get_wallet(empty_repo):
    """Verify storing and retrieving a wallet from the repository."""
    w1 = Wallet(student_id="test.student", balance_cents=3000, profile="standard")
    empty_repo.add_wallet(w1)

    retrieved = empty_repo.get_wallet("test.student")
    assert retrieved.student_id == "test.student"
    assert retrieved.balance_cents == 3000
    assert empty_repo.count() == 1


def test_add_duplicate_wallet_raises(empty_repo):
    """Verify that adding two wallets with the same student_id raises DuplicateAccountError."""
    empty_repo.add_wallet(Wallet(student_id="dup.student", balance_cents=1000))

    with pytest.raises(DuplicateAccountError):
        empty_repo.add_wallet(Wallet(student_id="dup.student", balance_cents=2000))


def test_get_nonexistent_wallet_raises(empty_repo):
    """Verify that querying an unknown student_id raises AccountNotFoundError."""
    with pytest.raises(AccountNotFoundError):
        empty_repo.get_wallet("unknown.student")


# ==============================================================================
# Task 2.2: Transfer & Transaction Integrity Tests (Student B)
# ==============================================================================

def test_transfer_success(funded_repo):
    """Verify that a valid transfer moves money from sender to receiver accurately.

    funded_repo contains:
      - 'alice.epita' : 5000 cents
      - 'bob.epita'   : 2000 cents
    """
    funded_repo.transfer("alice.epita", "bob.epita", 1500)

    assert funded_repo.get_wallet("alice.epita").balance_cents == 3500
    assert funded_repo.get_wallet("bob.epita").balance_cents == 3500


def test_transfer_insufficient_funds_leaves_balances_untouched(funded_repo):
    """Verify ATOMICITY: When sender lacks funds, InsufficientFundsError is raised

    AND both accounts retain their EXACT original balance without deduction.
    """
    alice_balance_before = funded_repo.get_wallet("alice.epita").balance_cents
    bob_balance_before = funded_repo.get_wallet("bob.epita").balance_cents

    with pytest.raises(InsufficientFundsError):
        funded_repo.transfer("bob.epita", "alice.epita", 9999)

    # CRITICAL ATOMICITY CHECK: no partial debit may occur on failure.
    assert funded_repo.get_wallet("bob.epita").balance_cents == bob_balance_before == 2000
    assert funded_repo.get_wallet("alice.epita").balance_cents == alice_balance_before == 5000


def test_transfer_negative_amount_raises(funded_repo):
    """Verify that transferring a negative or zero amount raises ValueError."""
    for invalid_amount in (-500, 0):
        with pytest.raises(ValueError, match="positive"):
            funded_repo.transfer("alice.epita", "bob.epita", invalid_amount)


def test_transfer_to_self_raises(funded_repo):
    """Verify that transferring to the exact same account raises ValueError."""
    with pytest.raises(ValueError, match="same"):
        funded_repo.transfer("alice.epita", "alice.epita", 500)


def test_transfer_unknown_account_raises(funded_repo):
    """Verify that transferring from or to an unregistered account raises AccountNotFoundError."""
    with pytest.raises(AccountNotFoundError):
        funded_repo.transfer("ghost.user", "alice.epita", 500)

    with pytest.raises(AccountNotFoundError):
        funded_repo.transfer("alice.epita", "ghost.user", 500)

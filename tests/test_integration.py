from unittest.mock import patch, AsyncMock, MagicMock
import pytest
from app import cli


def test_main_accepts_a_cancelled_download():
    with (
        patch("app.cli.command_manager"),
        patch("app.cli.download", new=AsyncMock(return_value=None)),
    ):
        cli.main()


def test_main_invokes_download():
    mock_args = MagicMock()
    with (
        patch("app.cli.command_manager", return_value=mock_args) as mock_cm,
        patch(
            "app.cli.download", new=AsyncMock(return_value={"success": True})
        ) as mock_dl,
    ):
        cli.main()
        mock_cm.assert_called_once()
        mock_dl.assert_awaited_once_with(mock_args)


def test_main_handles_keyboard_interrupt(capsys):
    with patch("app.cli.command_manager", side_effect=KeyboardInterrupt):
        cli.main()
    out = capsys.readouterr().out
    assert "cancelled" in out.lower()


@pytest.mark.parametrize(
    "results", [{"success": False}, [{"success": True}, {"success": False}]]
)
def test_main_exits_1_when_an_item_failed(results):
    with (
        patch("app.cli.command_manager"),
        patch("app.cli.download", new=AsyncMock(return_value=results)),
        pytest.raises(SystemExit) as exc,
    ):
        cli.main()
    assert exc.value.code == 1

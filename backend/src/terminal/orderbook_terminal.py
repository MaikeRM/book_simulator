"""
Simulador de Order Book no Terminal - Versão 2.0
Arquitetura completa com Market Engine, Traders e Price Generator.

Executar: uv run src/terminal/orderbook_terminal_v2.py [SYMBOL]
"""

import sys
import time
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.layout import Layout
from rich.panel import Panel
from rich.live import Live
from rich.text import Text
from rich.prompt import Prompt
from rich import box

# Adiciona path do projeto
from pathlib import Path
# Adiciona path do projeto (backend)
project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))

from src.core import (
    AssetConfig, AssetPresets, AssetClass,
    MarketEngine, PriceModel,
    TraderType
)

console = Console()


class TerminalUI:
    """Interface de terminal usando Rich"""
    
    def __init__(self, engine: MarketEngine):
        self.engine = engine
        self.config = engine.config
        self.book = engine.book
        self.speed = 0.12
        self.running = False
        self.show_traders = False
    
    def create_display(self) -> Layout:
        """Cria layout completo do terminal"""
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="info", size=4),
            Layout(name="stats", size=5),
            Layout(name="main"),
        )
        layout["main"].split_row(
            Layout(name="orderbook", ratio=2),
            Layout(name="right", ratio=1)
        )
        
        if self.show_traders:
            layout["right"].split_column(
                Layout(name="trades", ratio=1),
                Layout(name="traders", ratio=1)
            )
        else:
            layout["right"].update(self._create_trades())
        
        layout["header"].update(self._create_header())
        layout["info"].update(self._create_info())
        layout["stats"].update(self._create_stats())
        layout["orderbook"].update(self._create_orderbook())
        
        if self.show_traders:
            layout["trades"].update(self._create_trades())
            layout["traders"].update(self._create_traders_panel())
        
        return layout
    
    def _create_header(self) -> Panel:
        """Header com nome do ativo"""
        title = Text()
        title.append("📊 ", style="bold")
        title.append(f"{self.config.symbol} ", style="bold cyan")
        title.append(f"- {self.config.name} ", style="white")
        title.append(f"[{self.config.asset_class.value.upper()}]", style="dim")
        title.append(f"  Step: {self.engine.state.step}", style="dim yellow")
        
        return Panel(title, style="bold white on blue")
    
    def _create_info(self) -> Panel:
        """Informações do ativo e agentes"""
        info = Table(show_header=False, box=None, padding=(0, 2))
        for _ in range(4):
            info.add_column(justify="left")
        
        # Conta traders por tipo
        trader_counts = {}
        for t in self.engine.traders:
            ttype = t.trader_type.value
            trader_counts[ttype] = trader_counts.get(ttype, 0) + 1
        
        traders_str = " | ".join([f"{k}: {v}" for k, v in trader_counts.items()])
        
        info.add_row(
            f"📏 Tick: {self.config.tick_size}",
            f"📦 Lot: {self.config.lot_size}",
            f"🕐 {self.config.trading_session.value}",
            f"💧 {self.config.liquidity_profile.value}"
        )
        info.add_row(
            f"[dim]🤖 Traders: {len(self.engine.traders)}[/]",
            f"[dim]{traders_str}[/]",
            "", ""
        )
        
        return Panel(info, title="[dim]Configuração[/]", border_style="dim")
    
    def _create_stats(self) -> Panel:
        """Estatísticas de mercado"""
        stats = self.engine.stats
        
        tbl = Table(show_header=False, box=None, padding=(0, 2))
        for _ in range(4):
            tbl.add_column(justify="left")
        
        price_str = self.config.format_price(self.book.current_price)
        high_str = self.config.format_price(stats.high or self.book.current_price)
        low_str = self.config.format_price(stats.low or self.book.current_price)
        spread_str = self.config.format_price(self.book.spread)
        
        # Variação
        change = stats.price_change
        change_pct = stats.price_change_pct
        change_color = "green" if change >= 0 else "red"
        change_arrow = "▲" if change >= 0 else "▼"
        
        tbl.add_row(
            f"💰 Último: [bold {change_color}]${price_str}[/]",
            f"📈 Máxima: [green]${high_str}[/]",
            f"📉 Mínima: [red]${low_str}[/]",
            f"📊 Volume: {stats.total_volume:.2f}"
        )
        tbl.add_row(
            f"[{change_color}]{change_arrow} {change_pct:+.2f}%[/]",
            f"↔️  Spread: [yellow]${spread_str}[/] ({self.book.spread_bps:.1f}bps)",
            f"🔄 Trades: {stats.total_trades}",
            f"📐 VWAP: ${self.config.format_price(stats.vwap)}" if stats.vwap > 0 else ""
        )
        
        return Panel(tbl, title="[bold]Estatísticas[/]")
    
    def _create_orderbook(self) -> Panel:
        """Visualização do order book"""
        tbl = Table(title="📖 BOOK DE OFERTAS", show_lines=True, box=box.ROUNDED)
        tbl.add_column("Bid", justify="right", style="green")
        tbl.add_column("Qty", justify="right")
        tbl.add_column("", width=3)
        tbl.add_column("Ask", justify="right", style="red")
        tbl.add_column("Qty", justify="right")
        
        bids = [o for o in self.book.bids if o.is_active][:8]
        asks = [o for o in self.book.asks if o.is_active][:8]
        
        # Inverte asks para mostrar menor primeiro
        asks_display = list(reversed(asks[:5]))
        bids_display = bids[:5]
        
        max_rows = max(len(asks_display), len(bids_display), 5)
        
        for i in range(max_rows):
            bid_price = ""
            bid_size = ""
            ask_price = ""
            ask_size = ""
            
            if i < len(bids_display):
                bid_price = f"[bold green]{self.config.format_price(bids_display[i].price)}[/]"
                bid_size = f"{bids_display[i].display_size:.4f}"
            
            if i < len(asks_display):
                ask_price = f"[bold red]{self.config.format_price(asks_display[i].price)}[/]"
                ask_size = f"{asks_display[i].display_size:.4f}"
            
            tbl.add_row(bid_price, bid_size, "│", ask_price, ask_size)
        
        return Panel(tbl)
    
    def _create_trades(self) -> Panel:
        """Lista de trades recentes"""
        tbl = Table(title="📋 NEGOCIAÇÕES", show_lines=False, box=box.SIMPLE)
        tbl.add_column("Hora", style="dim")
        tbl.add_column("Preço", justify="right")
        tbl.add_column("Qtd", justify="right")
        tbl.add_column("", justify="center", width=2)
        
        for trade in list(self.book.trades)[:12]:
            color = "green" if trade.is_buy else "red"
            arrow = trade.direction_symbol
            
            tbl.add_row(
                trade.time_str,
                f"[{color}]{self.config.format_price(trade.price)}[/]",
                f"{trade.size:.4f}",
                f"[bold {color}]{arrow}[/]"
            )
        
        return Panel(tbl)
    
    def _create_traders_panel(self) -> Panel:
        """Painel com resumo dos traders"""
        tbl = Table(title="🤖 TRADERS", show_lines=False, box=box.SIMPLE)
        tbl.add_column("Tipo", style="cyan")
        tbl.add_column("Pos", justify="right")
        tbl.add_column("Ord", justify="right")
        
        # Agrupa por tipo
        by_type = {}
        for t in self.engine.traders:
            ttype = t.trader_type.value[:4]
            if ttype not in by_type:
                by_type[ttype] = {"pos": 0, "orders": 0}
            by_type[ttype]["pos"] += t.state.position
            by_type[ttype]["orders"] += t.state.orders_placed
        
        for ttype, data in by_type.items():
            pos_color = "green" if data["pos"] >= 0 else "red"
            tbl.add_row(
                ttype,
                f"[{pos_color}]{data['pos']:+.1f}[/]",
                str(data["orders"])
            )
        
        return Panel(tbl)
    
    def run(self):
        """Executa a simulação"""
        self.running = True
        
        with Live(self.create_display(), refresh_per_second=8, console=console) as live:
            try:
                while self.running:
                    self.engine.step()
                    live.update(self.create_display())
                    time.sleep(self.speed)
            except KeyboardInterrupt:
                console.print("\n[yellow]Simulação encerrada![/]")


def select_asset() -> AssetConfig:
    """Menu de seleção de ativo"""
    console.clear()
    console.print("\n[bold cyan]═══════════════════════════════════════════════════════════[/]")
    console.print("[bold cyan]       🏦 SIMULADOR DE ORDER BOOK v2.0 - Selecione o Ativo  [/]")
    console.print("[bold cyan]═══════════════════════════════════════════════════════════[/]\n")
    
    presets = AssetPresets.get_all_presets()
    
    # Agrupa por classe de ativo
    by_class = {}
    for symbol, config in presets.items():
        cls = config.asset_class.value
        if cls not in by_class:
            by_class[cls] = []
        by_class[cls].append((symbol, config))
    
    console.print("[bold]Ativos Disponíveis:[/]\n")
    
    idx = 1
    options = {}
    for cls_name, assets in by_class.items():
        console.print(f"[bold yellow]  {cls_name.upper()}[/]")
        for symbol, config in assets:
            console.print(f"    [{idx}] {symbol:10} - {config.name} (${config.initial_price:,.2f})")
            options[str(idx)] = config
            idx += 1
        console.print()
    
    console.print("[dim]  [0] Preço customizado[/]\n")
    
    choice = Prompt.ask(
        "[bold]Escolha uma opção[/]",
        choices=list(options.keys()) + ["0"],
        default="1"
    )
    
    if choice == "0":
        symbol = Prompt.ask("Símbolo", default="CUSTOM")
        price = float(Prompt.ask("Preço inicial", default="100"))
        return AssetConfig(
            symbol=symbol,
            name="Custom Asset",
            asset_class=AssetClass.STOCKS,
            initial_price=price
        )
    
    return options[choice]


def main():
    """Função principal"""
    if len(sys.argv) > 1:
        symbol = sys.argv[1].upper()
        config = AssetPresets.get_by_symbol(symbol)
        if not config:
            console.print(f"[red]Símbolo '{symbol}' não encontrado![/]")
            console.print(f"[dim]Disponíveis: {', '.join(AssetPresets.list_symbols())}[/]")
            return
    else:
        config = select_asset()
    
    console.clear()
    console.print(f"\n[bold cyan]🚀 Iniciando simulador: {config.symbol} - {config.name}[/]")
    console.print(f"[dim]Preço inicial: ${config.initial_price:,.{config.price_decimals}f}[/]")
    console.print(f"[dim]Classe: {config.asset_class.value} | Liquidez: {config.liquidity_profile.value}[/]")
    
    # Cria engine com todos os componentes
    engine = MarketEngine(config, price_model=PriceModel.JUMP_DIFFUSION, create_traders=True)
    
    console.print(f"[dim]Traders: {len(engine.traders)} agentes criados[/]")
    console.print("[dim]Pressione Ctrl+C para sair[/]\n")
    time.sleep(1.5)
    
    ui = TerminalUI(engine)
    ui.show_traders = True
    ui.run()


if __name__ == "__main__":
    main()

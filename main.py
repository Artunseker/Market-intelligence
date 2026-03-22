import sys, os, logging, subprocess
sys.path.insert(0, os.path.dirname(__file__))
logging.basicConfig(level=logging.WARNING)

import typer
import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from database.db import (
    init_db, get_or_create_category, upsert_product, get_all_categories,
    get_products_by_category, save_keywords, get_all_products
)
from scraper.market_scraper import MarketScraper
from analysis.market_analyzer import (
    calculate_opportunity_score, category_summary, top_opportunities,
    extract_keywords, price_distribution
)
from reports.report_generator import generate_report
from config import PAGES_PER_CATEGORY

app = typer.Typer(
    help="Market Intelligence — scrape and analyze e-commerce category listings.",
    add_completion=False,
)
console = Console()


@app.callback(invoke_without_command=True)
def main_callback(ctx: typer.Context):
    if ctx.invoked_subcommand is None:
        console.print(
            "Market Intelligence — build opportunity scores from scraped listings.\n"
            "Run [cyan]python main.py --help[/cyan]. Start with [cyan]scrape[/cyan].\n"
        )


@app.command("scrape")
def cmd_scrape(
    pages: int = typer.Option(
        PAGES_PER_CATEGORY, "--pages", "-p", help="Pages to fetch per category"
    ),
):
    """Fetch market data (default demo: books.toscrape.com)."""
    init_db()
    scraper = MarketScraper()

    console.print(Panel("[bold]Loading category list…[/bold]", border_style="cyan"))
    categories = scraper.get_categories()

    if not categories:
        console.print("[red]No categories found.[/red]")
        raise typer.Exit(1)

    console.print(f"[green]Found {len(categories)} categories.[/green]\n")

    total_scraped = 0
    for cat_info in categories:
        name = cat_info["name"]
        url = cat_info["url"]

        console.print(f"  📂 [bold cyan]{name.title()}[/bold cyan] …")
        cat_obj = get_or_create_category(name, url)

        with Progress(
            SpinnerColumn(),
            TextColumn(f"[dim]{name}[/dim]"),
            BarColumn(),
            transient=True,
            console=console,
        ) as prog:
            task = prog.add_task("scrape", total=pages)
            products = scraper.scrape_category(name, url, max_pages=pages)
            prog.update(task, completed=pages)

        for p in products:
            upsert_product(
                category_id=cat_obj.id,
                title=p["title"],
                price=p["price"],
                rating=p["rating"],
                num_ratings=p["num_ratings"],
                availability=p["availability"],
                seller=p["seller"],
                url=p["url"],
            )

        df_cat = pd.DataFrame(products)
        if not df_cat.empty:
            kws = extract_keywords(df_cat, top_n=20)
            save_keywords(cat_obj.id, kws)

        console.print(f"  [green]✓ Saved {len(products)} products.[/green]")
        total_scraped += len(products)

    console.print(f"\n[bold green]Done — {total_scraped} products scraped.[/bold green]")
    console.print("[dim]Next: python main.py analyze[/dim]")


@app.command("analyze")
def cmd_analyze():
    """Analyze scraped data and print summary tables."""
    init_db()
    all_prods = get_all_products()
    if not all_prods:
        console.print("[yellow]No data. Run [bold]python main.py scrape[/bold] first.[/yellow]")
        return

    cats = get_all_categories()
    rows = []
    for cat in cats:
        prods = get_products_by_category(cat.id)
        for p in prods:
            rows.append({
                "category": cat.name,
                "title": p.title,
                "price": p.price or 0,
                "rating": p.rating or 0,
                "num_ratings": p.num_ratings or 0,
                "availability": p.availability or "Unknown",
            })

    df = pd.DataFrame(rows)
    df = calculate_opportunity_score(df)

    pdist = price_distribution(df)
    console.print(Panel(
        f"Products : [bold]{len(df)}[/bold]\n"
        f"Avg price: [bold]£{pdist.get('mean', 0):.2f}[/bold]  "
        f"(£{pdist.get('min', 0):.2f} – £{pdist.get('max', 0):.2f})\n"
        f"In stock : [bold green]{(df['availability'] == 'In stock').mean() * 100:.1f}%[/bold green]\n"
        f"Avg rating: [bold yellow]{df['rating'].mean():.2f}[/bold yellow]",
        title="Market summary",
        border_style="blue",
    ))

    top = top_opportunities(df, 10)
    table = Table(title="Top 10 opportunities", border_style="bright_blue", show_lines=True)
    table.add_column("#", width=3, style="dim")
    table.add_column("Product", min_width=30)
    table.add_column("Cat.", style="magenta")
    table.add_column("Price", justify="right", style="green")
    table.add_column("Rating", justify="center")
    table.add_column("Stock", justify="center")
    table.add_column("Score", justify="right", style="bold yellow")

    for i, row in top.iterrows():
        stars = "★" * int(round(row["rating"])) + "☆" * (5 - int(round(row["rating"])))
        in_stk = "✅" if row["availability"] == "In stock" else "❌"
        table.add_row(
            str(i + 1),
            row["title"][:38],
            row["category"].title(),
            f"£{row['price']:.2f}",
            stars,
            in_stk,
            f"{row['opportunity_score']:.1f}",
        )

    console.print(table)

    cat_sum = category_summary(df)
    cat_tbl = Table(title="By category", border_style="cyan", show_lines=True)
    cat_tbl.add_column("Category")
    cat_tbl.add_column("Products", justify="right")
    cat_tbl.add_column("Avg £", justify="right")
    cat_tbl.add_column("Avg ★", justify="right")
    cat_tbl.add_column("Opp. score", justify="right", style="bold")
    for _, row in cat_sum.iterrows():
        cat_tbl.add_row(
            row["category"].title(),
            str(int(row["product_count"])),
            f"£{row['avg_price']:.2f}",
            f"{row['avg_rating']:.1f}",
            f"[yellow]{row['avg_opportunity']:.1f}[/yellow]",
        )
    console.print(cat_tbl)


@app.command("report")
def cmd_report():
    """Generate the HTML report and open it (macOS: open)."""
    init_db()
    console.print("[cyan]Building report…[/cyan]")
    out = generate_report()
    console.print(f"\n[bold green]Report ready:[/bold green] {out}")
    try:
        subprocess.run(["open", str(out)], check=False)
    except Exception:
        pass


@app.command("top")
def cmd_top(
    n: int = typer.Option(10, "--n", help="Number of rows to show"),
):
    """Print top N products by opportunity score."""
    init_db()
    all_prods = get_all_products()
    if not all_prods:
        console.print("[yellow]No data. Run python main.py scrape first.[/yellow]")
        return

    cats = get_all_categories()
    rows = []
    for cat in cats:
        for p in get_products_by_category(cat.id):
            rows.append({
                "category": cat.name,
                "title": p.title,
                "price": p.price or 0,
                "rating": p.rating or 0,
                "num_ratings": p.num_ratings or 0,
                "availability": p.availability or "Unknown",
            })
    df = pd.DataFrame(rows)
    df = calculate_opportunity_score(df)
    top = top_opportunities(df, n)
    if top.empty:
        console.print("[yellow]Nothing to show.[/yellow]")
        return
    table = Table(title=f"Top {n} opportunities", border_style="bright_blue", show_lines=True)
    table.add_column("#", width=3, style="dim")
    table.add_column("Product", min_width=28)
    table.add_column("Cat.", style="magenta")
    table.add_column("£", justify="right", style="green")
    table.add_column("Score", justify="right", style="bold yellow")
    for i, row in top.iterrows():
        table.add_row(
            str(i + 1),
            row["title"][:40],
            row["category"].title(),
            f"{row['price']:.2f}",
            f"{row['opportunity_score']:.1f}",
        )
    console.print(table)


if __name__ == "__main__":
    app()

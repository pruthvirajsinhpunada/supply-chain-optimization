#!/usr/bin/env python3
"""
Agentic Supply Chain Simulation using Mesa Framework
====================================================
Multi-agent simulation modeling suppliers, freight drivers, and warehouses
reacting to disruptions (port strike scenario).

Compares pre-optimization vs post-optimization resource allocations.
"""

import logging
import random
import json
from pathlib import Path

try:
    from mesa import Agent, Model
    from mesa.time import RandomActivation
    from mesa.datacollection import DataCollector
    MESA_AVAILABLE = True
except ImportError:
    MESA_AVAILABLE = False

# ─── Logging ─────────────────────────────────────────────────────────────────
LOG_DIR = Path(__file__).parent.parent / 'logs'
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / 'simulation.log', mode='w'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('simulation')

OUTPUT_DIR = Path(__file__).parent.parent / 'dashboard' / 'data'


# ═══════════════════════════════════════════════════════════════════════════════
# MESA-BASED AGENTS
# ═══════════════════════════════════════════════════════════════════════════════

if MESA_AVAILABLE:

    class SupplierAgent(Agent):
        """
        Represents a global supplier that adjusts pricing based on demand
        signals and disruption events.
        """
        def __init__(self, unique_id, model, name, base_price, capacity):
            super().__init__(unique_id, model)
            self.name = name
            self.base_price = base_price
            self.current_price = base_price
            self.capacity = capacity
            self.units_supplied = 0
            self.price_history = []

        def step(self):
            # React to disruptions
            disruption = self.model.current_disruption
            demand_multiplier = self.model.demand_multiplier

            if disruption == 'port_strike':
                # Increase price due to scarcity
                surge = random.uniform(1.15, 1.45)
                self.current_price = round(self.base_price * surge * demand_multiplier, 2)
                logger.info(f"  🔴 {self.name}: Price surged to ${self.current_price:.2f} (strike)")
            elif disruption == 'recovery':
                # Gradual price recovery
                recovery_rate = random.uniform(0.92, 0.98)
                self.current_price = round(max(self.base_price, self.current_price * recovery_rate), 2)
                logger.info(f"  🟡 {self.name}: Price recovering to ${self.current_price:.2f}")
            else:
                # Normal fluctuation
                noise = random.uniform(0.95, 1.05)
                self.current_price = round(self.base_price * noise, 2)

            # Supply units based on demand
            self.units_supplied = min(
                self.capacity,
                int(self.capacity * random.uniform(0.6, 1.0) / demand_multiplier)
            )
            self.price_history.append(self.current_price)


    class FreightDriverAgent(Agent):
        """
        Represents a freight driver/carrier that routes shipments and
        responds to port closures by rerouting.
        """
        def __init__(self, unique_id, model, name, primary_port, alt_port, base_cost):
            super().__init__(unique_id, model)
            self.name = name
            self.primary_port = primary_port
            self.alt_port = alt_port
            self.base_cost = base_cost
            self.current_cost = base_cost
            self.is_rerouted = False
            self.deliveries = 0
            self.delays = 0
            self.cost_history = []

        def step(self):
            disruption = self.model.current_disruption
            is_optimized = self.model.is_optimized

            if disruption == 'port_strike' and not self.is_rerouted:
                if is_optimized:
                    # Optimized allocation: faster rerouting decision
                    if random.random() > 0.3:  # 70% chance to reroute immediately
                        self.is_rerouted = True
                        reroute_cost = random.uniform(1.10, 1.25)
                        self.current_cost = round(self.base_cost * reroute_cost, 2)
                        logger.info(f"  🚛 {self.name}: Rerouted {self.primary_port}→{self.alt_port} (optimized, cost ${self.current_cost:.2f})")
                        self.deliveries += 1
                    else:
                        self.delays += 1
                        self.current_cost = round(self.base_cost * 1.40, 2)
                        logger.info(f"  ⏳ {self.name}: Delayed at {self.primary_port}")
                else:
                    # Pre-optimization: slower, more costly response
                    if random.random() > 0.6:  # Only 40% chance to reroute
                        self.is_rerouted = True
                        reroute_cost = random.uniform(1.30, 1.60)
                        self.current_cost = round(self.base_cost * reroute_cost, 2)
                        logger.info(f"  🚛 {self.name}: Rerouted (suboptimal, cost ${self.current_cost:.2f})")
                        self.deliveries += 1
                    else:
                        self.delays += 1
                        self.current_cost = round(self.base_cost * 1.80, 2)
                        logger.info(f"  ⏳ {self.name}: Stuck at {self.primary_port} (no optimization)")

            elif disruption == 'recovery':
                self.is_rerouted = False
                recovery = random.uniform(0.90, 0.98)
                self.current_cost = round(max(self.base_cost, self.current_cost * recovery), 2)
                self.deliveries += 1

            else:
                self.current_cost = round(self.base_cost * random.uniform(0.95, 1.05), 2)
                self.deliveries += 1
                self.is_rerouted = False

            self.cost_history.append(self.current_cost)


    class WarehouseAgent(Agent):
        """
        Represents a warehouse that manages inventory capacity and
        triggers reorder points.
        """
        def __init__(self, unique_id, model, name, max_capacity, current_stock, reorder_point):
            super().__init__(unique_id, model)
            self.name = name
            self.max_capacity = max_capacity
            self.current_stock = current_stock
            self.reorder_point = reorder_point
            self.stock_history = []
            self.overflow_events = 0

        def step(self):
            # Consume stock (simulate demand)
            consumption = random.randint(20, 80)
            self.current_stock = max(0, self.current_stock - consumption)

            # Receive shipments from drivers
            inbound = sum(
                random.randint(30, 100)
                for agent in self.model.schedule.agents
                if isinstance(agent, FreightDriverAgent) and agent.deliveries > 0
            ) // max(1, sum(1 for a in self.model.schedule.agents if isinstance(a, WarehouseAgent)))

            new_stock = self.current_stock + inbound
            if new_stock > self.max_capacity:
                self.overflow_events += 1
                self.current_stock = self.max_capacity
                logger.info(f"  📦 {self.name}: OVERFLOW! Capped at {self.max_capacity}")
            else:
                self.current_stock = new_stock

            # Check reorder point
            if self.current_stock < self.reorder_point:
                logger.info(f"  ⚠️  {self.name}: Below reorder point ({self.current_stock}/{self.reorder_point})")

            self.stock_history.append(self.current_stock)


    # ═══════════════════════════════════════════════════════════════════════════
    # SUPPLY CHAIN MODEL
    # ═══════════════════════════════════════════════════════════════════════════

    class SupplyChainModel(Model):
        """
        Full supply chain simulation with port strike disruption.
        """
        def __init__(self, is_optimized=True, num_days=60, seed=42):
            super().__init__()
            self.is_optimized = is_optimized
            self.num_days = num_days
            self.current_day = 0
            self.current_disruption = 'normal'
            self.demand_multiplier = 1.0
            self.random = random.Random(seed)
            random.seed(seed)

            # Strike parameters: days 15-28 (2-week strike)
            self.strike_start = 15
            self.strike_end = 28
            self.recovery_end = 38

            self.schedule = RandomActivation(self)

            # Create agents
            suppliers = [
                ("Shanghai Electronics Co.", 45.00, 500),
                ("Shenzhen Components Ltd.", 38.00, 400),
                ("Guangzhou Accessories Inc.", 32.00, 600),
            ]
            for i, (name, price, cap) in enumerate(suppliers):
                agent = SupplierAgent(i, self, name, price, cap)
                self.schedule.add(agent)

            drivers = [
                ("Pacific Express", "Los Angeles", "Seattle", 120.0),
                ("Atlantic Freight", "Newark", "Savannah", 145.0),
                ("Trans-Continental", "Los Angeles", "Houston", 135.0),
                ("Global Shipping Co.", "Newark", "Norfolk", 155.0),
            ]
            for i, (name, primary, alt, cost) in enumerate(drivers):
                agent = FreightDriverAgent(len(suppliers) + i, self, name, primary, alt, cost)
                self.schedule.add(agent)

            warehouses = [
                ("West Coast Hub", 5000, 3200, 1000),
                ("East Coast Hub", 4500, 2800, 900),
                ("Central Depot", 6000, 4100, 1200),
                ("Southeast Facility", 3500, 2100, 700),
                ("Pacific Northwest", 4000, 2600, 800),
            ]
            for i, (name, cap, stock, reorder) in enumerate(warehouses):
                agent = WarehouseAgent(
                    len(suppliers) + len(drivers) + i,
                    self, name, cap, stock, reorder
                )
                self.schedule.add(agent)

            # Data collector
            self.datacollector = DataCollector(
                model_reporters={
                    "day": lambda m: m.current_day,
                    "disruption": lambda m: m.current_disruption,
                    "avg_supplier_price": lambda m: sum(
                        a.current_price for a in m.schedule.agents if isinstance(a, SupplierAgent)
                    ) / max(1, sum(1 for a in m.schedule.agents if isinstance(a, SupplierAgent))),
                    "avg_freight_cost": lambda m: sum(
                        a.current_cost for a in m.schedule.agents if isinstance(a, FreightDriverAgent)
                    ) / max(1, sum(1 for a in m.schedule.agents if isinstance(a, FreightDriverAgent))),
                    "total_delays": lambda m: sum(
                        a.delays for a in m.schedule.agents if isinstance(a, FreightDriverAgent)
                    ),
                    "total_deliveries": lambda m: sum(
                        a.deliveries for a in m.schedule.agents if isinstance(a, FreightDriverAgent)
                    ),
                    "avg_warehouse_stock": lambda m: sum(
                        a.current_stock for a in m.schedule.agents if isinstance(a, WarehouseAgent)
                    ) / max(1, sum(1 for a in m.schedule.agents if isinstance(a, WarehouseAgent))),
                    "total_daily_cost": lambda m: sum(
                        a.current_price for a in m.schedule.agents if isinstance(a, SupplierAgent)
                    ) + sum(
                        a.current_cost for a in m.schedule.agents if isinstance(a, FreightDriverAgent)
                    ),
                }
            )

        def step(self):
            self.current_day += 1

            # Determine disruption phase
            if self.strike_start <= self.current_day <= self.strike_end:
                self.current_disruption = 'port_strike'
                self.demand_multiplier = 1.3 + (self.current_day - self.strike_start) * 0.05
                if self.current_day == self.strike_start:
                    logger.warning(f"\n🚨 DAY {self.current_day}: PORT STRIKE BEGINS!")
            elif self.strike_end < self.current_day <= self.recovery_end:
                self.current_disruption = 'recovery'
                self.demand_multiplier = max(1.0, self.demand_multiplier * 0.92)
                if self.current_day == self.strike_end + 1:
                    logger.info(f"\n🟢 DAY {self.current_day}: STRIKE ENDS — Recovery phase")
            else:
                self.current_disruption = 'normal'
                self.demand_multiplier = 1.0

            if self.current_day % 5 == 0:
                logger.info(f"\n📅 Day {self.current_day} | Phase: {self.current_disruption} | "
                           f"Demand: {self.demand_multiplier:.2f}x")

            self.schedule.step()
            self.datacollector.collect(self)

        def run(self):
            scenario = "OPTIMIZED" if self.is_optimized else "PRE-OPTIMIZATION"
            logger.info(f"\n{'═' * 60}")
            logger.info(f"  SUPPLY CHAIN SIMULATION — {scenario}")
            logger.info(f"  {self.num_days} days | Port Strike: Day {self.strike_start}-{self.strike_end}")
            logger.info(f"{'═' * 60}")

            for _ in range(self.num_days):
                self.step()

            return self.datacollector.get_model_dataframe()


# ═══════════════════════════════════════════════════════════════════════════════
# FALLBACK SIMULATION (if Mesa not installed)
# ═══════════════════════════════════════════════════════════════════════════════

def run_fallback_simulation(is_optimized=True, num_days=60, seed=42):
    """Simple simulation fallback if Mesa is not installed."""
    random.seed(seed)
    results = []

    strike_start, strike_end, recovery_end = 15, 28, 38
    base_cost = 500 if not is_optimized else 380

    for day in range(1, num_days + 1):
        if strike_start <= day <= strike_end:
            disruption = 'port_strike'
            cost_mult = random.uniform(1.3, 1.8) if not is_optimized else random.uniform(1.1, 1.3)
            delays = random.randint(2, 5) if not is_optimized else random.randint(0, 2)
        elif strike_end < day <= recovery_end:
            disruption = 'recovery'
            cost_mult = random.uniform(1.1, 1.3) if not is_optimized else random.uniform(1.0, 1.1)
            delays = random.randint(0, 2) if not is_optimized else 0
        else:
            disruption = 'normal'
            cost_mult = random.uniform(0.95, 1.05)
            delays = 0

        results.append({
            'day': day,
            'disruption': disruption,
            'avg_supplier_price': round(40 * cost_mult + random.gauss(0, 2), 2),
            'avg_freight_cost': round(base_cost * cost_mult / 4 + random.gauss(0, 5), 2),
            'total_delays': delays,
            'total_deliveries': max(0, 4 - delays),
            'avg_warehouse_stock': round(3000 - day * 15 + random.gauss(0, 100), 0),
            'total_daily_cost': round(base_cost * cost_mult + random.gauss(0, 20), 2),
        })

    return results


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    """Run both pre-optimization and post-optimization simulations."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = {}

    for scenario, is_optimized in [("pre_optimization", False), ("post_optimization", True)]:
        logger.info(f"\n{'#' * 60}")
        logger.info(f"# Running {scenario.upper()} scenario")
        logger.info(f"{'#' * 60}")

        if MESA_AVAILABLE:
            model = SupplyChainModel(is_optimized=is_optimized, num_days=60, seed=42)
            df = model.run()
            data = df.reset_index().to_dict('records')
            # Clean up the data for JSON serialization
            clean_data = []
            for i, row in enumerate(data):
                clean_data.append({
                    'day': i + 1,
                    'disruption': row.get('disruption', 'normal'),
                    'avg_supplier_price': round(float(row.get('avg_supplier_price', 0)), 2),
                    'avg_freight_cost': round(float(row.get('avg_freight_cost', 0)), 2),
                    'total_delays': int(row.get('total_delays', 0)),
                    'total_deliveries': int(row.get('total_deliveries', 0)),
                    'avg_warehouse_stock': round(float(row.get('avg_warehouse_stock', 0)), 0),
                    'total_daily_cost': round(float(row.get('total_daily_cost', 0)), 2),
                })
            results[scenario] = clean_data
        else:
            logger.warning("Mesa not installed — using fallback simulation")
            results[scenario] = run_fallback_simulation(is_optimized=is_optimized)

    # Save results
    output_file = OUTPUT_DIR / 'simulation_results.json'
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    logger.info(f"\n💾 Simulation results saved to: {output_file}")

    # Print summary comparison
    logger.info("\n" + "═" * 60)
    logger.info("SIMULATION COMPARISON SUMMARY")
    logger.info("═" * 60)

    for scenario in ['pre_optimization', 'post_optimization']:
        data = results[scenario]
        strike_days = [d for d in data if d['disruption'] == 'port_strike']
        total_cost = sum(d['total_daily_cost'] for d in data)
        strike_cost = sum(d['total_daily_cost'] for d in strike_days)
        total_delays = sum(d['total_delays'] for d in data)

        logger.info(f"\n  {scenario.upper()}:")
        logger.info(f"    Total cost (60 days):    ${total_cost:>10,.2f}")
        logger.info(f"    Strike period cost:      ${strike_cost:>10,.2f}")
        logger.info(f"    Total delivery delays:   {total_delays:>10}")

    # Calculate savings
    pre_cost = sum(d['total_daily_cost'] for d in results['pre_optimization'])
    post_cost = sum(d['total_daily_cost'] for d in results['post_optimization'])
    savings = pre_cost - post_cost
    pct = (savings / pre_cost * 100) if pre_cost > 0 else 0

    logger.info(f"\n  💰 TOTAL SAVINGS: ${savings:,.2f} ({pct:.1f}% reduction)")
    logger.info("═" * 60)

    return results


if __name__ == '__main__':
    main()

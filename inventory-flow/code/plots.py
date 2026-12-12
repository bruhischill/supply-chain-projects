"""
ISyE 6336 Supply Chain Engineering II - Homework 1 Visualizations
Cumulative Curve Diagrams
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

# Set up plotting style
plt.style.use('default')
plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 10

# ============================================================================
# Question 1, Part 1: Continuous cumulative curves (no batching)
# ============================================================================

def plot_q1_part1():
    """Plot continuous cumulative curves for Question 1 Part 1"""
    
    # Parameters
    lambda_pallets = 40  # pallets per week
    tau = 3.5  # days occupation time
    days_per_week = 7
    lambda_per_day = lambda_pallets / days_per_week
    
    # Time range: 0 to 3 weeks
    t = np.linspace(0, 21, 1000)
    
    # Cumulative departures from S
    cum_departures = lambda_per_day * t
    
    # Cumulative arrivals at D (delayed by tau)
    cum_arrivals = np.where(t >= tau, lambda_per_day * (t - tau), 0)
    
    # Create figure
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Plot cumulative curves
    ax.plot(t, cum_departures, 'b-', linewidth=2, label='Departures from S')
    ax.plot(t, cum_arrivals, 'r-', linewidth=2, label='Arrivals at D')
    
    # Show the average inventory (vertical distance)
    t_marker = 14  # day 14
    dep_marker = lambda_per_day * t_marker
    arr_marker = lambda_per_day * (t_marker - tau)
    avg_inventory = lambda_per_day * tau
    
    # Draw vertical line showing inventory
    ax.plot([t_marker, t_marker], [arr_marker, dep_marker], 'g--', linewidth=2, 
            label=f'Avg Pipeline Inventory = {avg_inventory:.1f} pallets')
    ax.plot(t_marker, dep_marker, 'go', markersize=8)
    ax.plot(t_marker, arr_marker, 'ro', markersize=8)
    
    # Draw horizontal line showing time
    t_marker2 = 10.5
    pallets_marker = lambda_per_day * t_marker2
    ax.plot([t_marker2, t_marker2 + tau], [pallets_marker, pallets_marker], 
            'm--', linewidth=2, label=f'Avg Time = {tau} days')
    ax.plot(t_marker2, pallets_marker, 'bo', markersize=8)
    ax.plot(t_marker2 + tau, pallets_marker, 'ro', markersize=8)
    
    ax.set_xlabel('Time (days)', fontsize=12)
    ax.set_ylabel('Cumulative Pallets', fontsize=12)
    ax.set_title('Q1 Part 1: Continuous Flow Cumulative Curves', fontsize=14, fontweight='bold')
    ax.legend(fontsize=11, loc='upper left')
    ax.grid(True, alpha=0.3)
    ax.set_xlim(0, 21)
    
    plt.tight_layout()
    plt.savefig('./Downloads\\isye6336_hw1\\q1_part1_continuous.png', dpi=300, bbox_inches='tight')
    print("Saved: q1_part1_continuous.png")
    plt.close()

# ============================================================================
# Question 1, Part 2: Batched cumulative curves
# ============================================================================

def plot_q1_part2():
    """Plot batched cumulative curves for Question 1 Part 2"""
    
    # Parameters
    lambda_pallets = 40  # pallets per week
    Q = 26  # pallets per trailer
    tau = 3.5  # days occupation time
    days_per_week = 7
    lambda_per_day = lambda_pallets / days_per_week
    
    # Headway
    headway = days_per_week / (lambda_pallets / Q)  # days per trailer
    
    # Time range: 0 to 3 weeks
    t = np.linspace(0, 21, 10000)
    
    # Cumulative departures from S (step function with batches)
    cum_departures = np.zeros_like(t)
    dispatch_times = np.arange(0, 21, headway)
    for i, dispatch_time in enumerate(dispatch_times):
        cum_departures[t >= dispatch_time] = (i + 1) * Q
    
    # Cumulative arrivals at D (delayed by tau)
    cum_arrivals = np.zeros_like(t)
    arrival_times = dispatch_times + tau
    for i, arrival_time in enumerate(arrival_times):
        cum_arrivals[t >= arrival_time] = (i + 1) * Q
    
    # Create figure
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # Plot cumulative curves
    ax.plot(t, cum_departures, 'b-', linewidth=2, label='Departures from S (batched)')
    ax.plot(t, cum_arrivals, 'r-', linewidth=2, label='Arrivals at D (batched)')
    
    # Plot continuous average for reference
    cum_avg = lambda_per_day * t
    ax.plot(t, cum_avg, 'b--', linewidth=1, alpha=0.5, label='Average departure rate')
    ax.plot(t, np.where(t >= tau, cum_avg - lambda_per_day * tau, 0), 
            'r--', linewidth=1, alpha=0.5, label='Average arrival rate')
    
    # Calculate and show maximum inventory
    inventory = cum_departures - cum_arrivals
    max_inv_idx = np.argmax(inventory)
    max_inv = inventory[max_inv_idx]
    t_max = t[max_inv_idx]
    
    # Mark maximum inventory
    ax.plot([t_max, t_max], [cum_arrivals[max_inv_idx], cum_departures[max_inv_idx]], 
            'g-', linewidth=3, label=f'Max Pipeline Inventory = {max_inv:.0f} pallets')
    ax.plot(t_max, cum_departures[max_inv_idx], 'go', markersize=10)
    ax.plot(t_max, cum_arrivals[max_inv_idx], 'ro', markersize=10)
    
    ax.set_xlabel('Time (days)', fontsize=12)
    ax.set_ylabel('Cumulative Pallets', fontsize=12)
    ax.set_title(f'Q1 Part 2: Batched Dispatch Cumulative Curves (Q={Q}, Headway={headway:.2f} days)', 
                 fontsize=14, fontweight='bold')
    ax.legend(fontsize=11, loc='upper left')
    ax.grid(True, alpha=0.3)
    ax.set_xlim(0, 21)
    
    plt.tight_layout()
    plt.savefig('./Downloads\\isye6336_hw1\\q1_part2_batched.png', dpi=300, bbox_inches='tight')
    print("Saved: q1_part2_batched.png")
    plt.close()

# ============================================================================
# Question 1, Part 4: Promotional cycle with varying demand
# ============================================================================

def plot_q1_part4():
    """Plot cumulative curves for promotional cycle (Question 1 Part 4)"""
    
    # Parameters
    lambda_L = 30  # pallets per week (weeks 1-6)
    lambda_H = 70  # pallets per week (weeks 7-8)
    tau = 3.5  # days occupation time
    days_per_week = 7
    
    lambda_L_per_day = lambda_L / days_per_week
    lambda_H_per_day = lambda_H / days_per_week
    
    # Time range: 0 to 16 weeks (two cycles)
    t = np.linspace(0, 16 * 7, 10000)
    
    # Cumulative departures from S (piecewise linear)
    cum_departures = np.zeros_like(t)
    
    # Build piecewise for each cycle
    for cycle in range(2):
        cycle_start = cycle * 8 * 7
        cycle_end = (cycle + 1) * 8 * 7
        low_end = cycle_start + 6 * 7
        
        # Pallets accumulated in previous cycles
        prev_pallets = cycle * (lambda_L * 6 + lambda_H * 2)
        
        # Low demand period (weeks 1-6 of cycle)
        mask_low = (t >= cycle_start) & (t < low_end)
        cum_departures[mask_low] = prev_pallets + lambda_L_per_day * (t[mask_low] - cycle_start)
        
        # High demand period (weeks 7-8 of cycle)
        mask_high = (t >= low_end) & (t < cycle_end)
        low_period_pallets = lambda_L * 6
        cum_departures[mask_high] = prev_pallets + low_period_pallets + lambda_H_per_day * (t[mask_high] - low_end)
        
        # After cycle end
        mask_after = t >= cycle_end
        if cycle == 1:  # Last cycle
            cum_departures[mask_after] = prev_pallets + lambda_L * 6 + lambda_H * 2
    
    # Cumulative arrivals at D (delayed by tau)
    cum_arrivals = np.interp(t, t + tau, cum_departures, left=0)
    
    # Calculate pipeline inventory
    inventory = cum_departures - cum_arrivals
    
    # Find min, max, avg
    # Focus on steady state (after initial ramp-up)
    steady_mask = t > tau + 7  # After first week + tau
    min_inv = np.min(inventory[steady_mask])
    max_inv = np.max(inventory[steady_mask])
    avg_inv = np.mean(inventory[steady_mask])
    
    # Create figure with two subplots
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))
    
    # Subplot 1: Cumulative curves
    ax1.plot(t/7, cum_departures, 'b-', linewidth=2, label='Departures from S')
    ax1.plot(t/7, cum_arrivals, 'r-', linewidth=2, label='Arrivals at D')
    
    # Mark cycle boundaries
    for cycle in range(3):
        week_6 = (cycle * 8 + 6)
        week_8 = (cycle * 8 + 8)
        if week_6 <= 16:
            ax1.axvline(week_6, color='gray', linestyle='--', alpha=0.5)
        if week_8 <= 16:
            ax1.axvline(week_8, color='gray', linestyle='--', alpha=0.5)
    
    # Add labels for demand periods
    ax1.text(3, ax1.get_ylim()[1] * 0.95, f'λ = {lambda_L} pallets/week', 
             ha='center', fontsize=10, bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.7))
    ax1.text(7, ax1.get_ylim()[1] * 0.95, f'λ = {lambda_H} pallets/week', 
             ha='center', fontsize=10, bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.7))
    
    ax1.set_xlabel('Time (weeks)', fontsize=12)
    ax1.set_ylabel('Cumulative Pallets', fontsize=12)
    ax1.set_title('Q1 Part 4: Promotional Cycle - Cumulative Curves', fontsize=14, fontweight='bold')
    ax1.legend(fontsize=11, loc='upper left')
    ax1.grid(True, alpha=0.3)
    ax1.set_xlim(0, 16)
    
    # Subplot 2: Pipeline inventory over time
    ax2.plot(t/7, inventory, 'g-', linewidth=2, label='Pipeline Inventory')
    ax2.axhline(min_inv, color='blue', linestyle='--', linewidth=1.5, 
                label=f'Min = {min_inv:.1f} pallets')
    ax2.axhline(max_inv, color='red', linestyle='--', linewidth=1.5, 
                label=f'Max = {max_inv:.1f} pallets')
    ax2.axhline(avg_inv, color='orange', linestyle='--', linewidth=1.5, 
                label=f'Avg = {avg_inv:.1f} pallets')
    
    # Mark cycle boundaries
    for cycle in range(3):
        week_6 = (cycle * 8 + 6)
        week_8 = (cycle * 8 + 8)
        if week_6 <= 16:
            ax2.axvline(week_6, color='gray', linestyle='--', alpha=0.5)
        if week_8 <= 16:
            ax2.axvline(week_8, color='gray', linestyle='--', alpha=0.5)
    
    ax2.set_xlabel('Time (weeks)', fontsize=12)
    ax2.set_ylabel('Pipeline Inventory (pallets)', fontsize=12)
    ax2.set_title('Pipeline Inventory Over Time', fontsize=14, fontweight='bold')
    ax2.legend(fontsize=11, loc='upper right')
    ax2.grid(True, alpha=0.3)
    ax2.set_xlim(0, 16)
    
    plt.tight_layout()
    plt.savefig('./Downloads\\isye6336_hw1\\q1_part4_promotional.png', dpi=300, bbox_inches='tight')
    print("Saved: q1_part4_promotional.png")
    plt.close()

# ============================================================================
# Main execution
# ============================================================================

if __name__ == '__main__':
    print("Generating visualizations for Homework 1...")
    print()
    
    print("Creating Question 1 Part 1 plot...")
    plot_q1_part1()
    
    print("Creating Question 1 Part 2 plot...")
    plot_q1_part2()
    
    print("Creating Question 1 Part 4 plot...")
    plot_q1_part4()
    
    print()
    print("All visualizations completed!")

import csv
import statistics
from collections import Counter
from typing import List, Tuple, Dict

def parse_value(val):
    """Convert value to float, treating D$Q and - as 0"""
    if val in ['D$Q', '-', '']:
        return 0.0
    val = val.replace(',', '')
    try:
        return float(val)
    except ValueError:
        return 0.0

def read_leaderboard(filename):
    """Read and parse the leaderboard CSV"""
    players = []
    
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        rows = list(reader)
    
    leaderboard_start = 2
    leaderboard_end = 27
    spending_start = 32
    
    for i in range(leaderboard_start, leaderboard_end):
        row = rows[i]
        if len(row) < 25:
            continue
            
        player_name = row[1]
        if not player_name or player_name == 'Points Totals':
            continue
        
        round_scores = []
        for j in range(2, 24):
            score = parse_value(row[j])
            round_scores.append(score)
        
        total_points = parse_value(row[26]) if len(row) > 26 else 0
        total_spending = parse_value(row[27]) if len(row) > 27 else 0
        
        players.append({
            'name': player_name,
            'round_scores': round_scores,
            'total_points': total_points,
            'total_spending': total_spending,
            'original_row': row
        })
    
    # Read spending data for each round
    spending_data = {}
    for i in range(spending_start, spending_start + 25):
        if i >= len(rows):
            break
        row = rows[i]
        if len(row) < 25:
            continue
        player_name = row[1]
        if not player_name or player_name == 'Spending Totals':
            continue
        
        round_spending = []
        for j in range(2, 24):
            spend = parse_value(row[j])
            round_spending.append(spend)
        
        spending_data[player_name] = round_spending
    
    # Add spending data to players
    for player in players:
        if player['name'] in spending_data:
            player['round_spending'] = spending_data[player['name']]
        else:
            player['round_spending'] = [0.0] * 22
    
    return players

def calculate_consistency_metrics(player):
    """Calculate consistency metrics for a player"""
    non_zero_scores = [s for s in player['round_scores'] if s > 0]
    
    if len(non_zero_scores) < 2:
        return {
            'std_dev': float('inf'),  # High value = low consistency
            'coefficient_variation': float('inf'),
            'mean_score': non_zero_scores[0] if non_zero_scores else 0,
            'median_score': non_zero_scores[0] if non_zero_scores else 0,
            'range': 0,
            'num_scores': len(non_zero_scores)
        }
    
    mean_score = statistics.mean(non_zero_scores)
    std_dev = statistics.stdev(non_zero_scores)
    coefficient_variation = (std_dev / mean_score * 100) if mean_score > 0 else float('inf')
    
    return {
        'std_dev': std_dev,
        'coefficient_variation': coefficient_variation,
        'mean_score': mean_score,
        'median_score': statistics.median(non_zero_scores),
        'range': max(non_zero_scores) - min(non_zero_scores),
        'num_scores': len(non_zero_scores)
    }

def calculate_participation_metrics(player):
    """Calculate participation metrics"""
    participations = sum(1 for s in player['round_scores'] if s > 0)
    non_participations = sum(1 for s in player['round_scores'] if s == 0)
    participation_rate = (participations / 22) * 100
    
    return {
        'participations': participations,
        'non_participations': non_participations,
        'participation_rate': participation_rate
    }

def calculate_spending_efficiency_metrics(player):
    """Calculate spending efficiency in top performances"""
    scores = player['round_scores']
    spending = player['round_spending']
    
    non_zero_pairs = [(s, sp) for s, sp in zip(scores, spending) if s > 0]
    
    if not non_zero_pairs:
        return {
            'avg_spending_all': 0,
            'avg_spending_top_half': 0,
            'avg_spending_above_median': 0,
            'efficiency_ratio': float('inf'),
            'best_single_efficiency': float('inf'),
            'worst_single_efficiency': float('inf')
        }
    
    all_scores = [p[0] for p in non_zero_pairs]
    all_spending = [p[1] for p in non_zero_pairs]
    
    avg_spending_all = statistics.mean(all_spending) if all_spending else 0
    
    # Calculate median
    median_score = statistics.median(all_scores)
    
    # Above median performances
    above_median = [(s, sp) for s, sp in non_zero_pairs if s > median_score]
    avg_spending_above_median = statistics.mean([p[1] for p in above_median]) if above_median else avg_spending_all
    
    # Top half by rank
    sorted_pairs = sorted(non_zero_pairs, key=lambda x: x[0], reverse=True)
    top_half = sorted_pairs[:len(sorted_pairs)//2] if len(sorted_pairs) > 1 else sorted_pairs
    avg_spending_top_half = statistics.mean([p[1] for p in top_half])
    
    # Efficiency per point in top performances
    efficiency_values = [sp/s for s, sp in non_zero_pairs if s > 0]
    
    return {
        'avg_spending_all': avg_spending_all,
        'avg_spending_top_half': avg_spending_top_half,
        'avg_spending_above_median': avg_spending_above_median,
        'efficiency_ratio': avg_spending_above_median / avg_spending_all if avg_spending_all > 0 else 1,
        'best_single_efficiency': min(efficiency_values) if efficiency_values else float('inf'),
        'worst_single_efficiency': max(efficiency_values) if efficiency_values else 0
    }

def calculate_head_to_head(player1, player2):
    """Compare two players head-to-head across all rounds"""
    wins = 0
    losses = 0
    ties = 0
    
    for s1, s2 in zip(player1['round_scores'], player2['round_scores']):
        if s1 > s2:
            wins += 1
        elif s2 > s1:
            losses += 1
        else:
            ties += 1
    
    return {
        'wins': wins,
        'losses': losses,
        'ties': ties,
        'win_rate': (wins / 22) * 100
    }

def reverse_chronological_countback(player1, player2):
    """Compare most recent performances first"""
    # Start from R22 (index 21) and work backwards
    for i in range(21, -1, -1):
        s1 = player1['round_scores'][i]
        s2 = player2['round_scores'][i]
        if s1 > s2:
            return -1  # player1 ranks higher
        elif s2 > s1:
            return 1   # player2 ranks higher
    return 0  # Complete tie

def calculate_best_single_performance(player):
    """Find the best single event performance"""
    return max(player['round_scores']) if player['round_scores'] else 0

def analyze_all_tiebreakers():
    """Comprehensive analysis of all tiebreaker methods"""
    
    players = read_leaderboard('leaderboard.csv')
    
    # Calculate all metrics for each player
    for player in players:
        player['consistency'] = calculate_consistency_metrics(player)
        player['participation'] = calculate_participation_metrics(player)
        player['spending_efficiency'] = calculate_spending_efficiency_metrics(player)
        player['best_performance'] = calculate_best_single_performance(player)
    
    # Sort by total points (primary criterion)
    players_sorted = sorted(players, key=lambda x: x['total_points'], reverse=True)
    
    print("=" * 120)
    print("COMPREHENSIVE TIEBREAKER ANALYSIS")
    print("=" * 120)
    print()
    
    # Print detailed metrics for all players
    print("DETAILED METRICS FOR ALL PLAYERS")
    print("-" * 120)
    print(f"{'Rank':<5} {'Player':<35} {'Points':<8} {'Spend':<10} {'Consist':<10} {'Particip':<10} {'Best':<6}")
    print("-" * 120)
    
    for rank, player in enumerate(players_sorted, 1):
        consist_score = player['consistency']['std_dev']
        consist_str = f"{consist_score:.2f}" if consist_score != float('inf') else "N/A"
        
        print(f"{rank:<5} {player['name']:<35} {player['total_points']:>7.0f} "
              f"${player['total_spending']:>8.2f}m {consist_str:<10} "
              f"{player['participation']['participations']:>2}/22      "
              f"{player['best_performance']:>5.0f}")
    
    print()
    print("=" * 120)
    print("ALTERNATIVE TIEBREAKER RANKINGS")
    print("=" * 120)
    print()
    
    # 1. CONSISTENCY RANKING (Standard Deviation - lower is better)
    print("1. CONSISTENCY RANKING (by Standard Deviation - Lower = More Consistent)")
    print("-" * 120)
    players_by_consistency = sorted(players, 
                                   key=lambda x: (x['consistency']['std_dev'], -x['total_points']))
    
    for rank, player in enumerate(players_by_consistency[:10], 1):
        std_dev = player['consistency']['std_dev']
        cv = player['consistency']['coefficient_variation']
        std_str = f"{std_dev:.2f}" if std_dev != float('inf') else "N/A"
        cv_str = f"{cv:.1f}%" if cv != float('inf') else "N/A"
        
        print(f"  {rank:2}. {player['name']:<35} - SD: {std_str:<8} CV: {cv_str:<8} "
              f"Mean: {player['consistency']['mean_score']:.1f} pts")
    
    print()
    
    # 2. PARTICIPATION RANKING
    print("2. PARTICIPATION RANKING (Most Events Participated)")
    print("-" * 120)
    players_by_participation = sorted(players, 
                                     key=lambda x: (-x['participation']['participations'], 
                                                   -x['total_points']))
    
    for rank, player in enumerate(players_by_participation[:10], 1):
        part = player['participation']
        print(f"  {rank:2}. {player['name']:<35} - {part['participations']:2}/22 events "
              f"({part['participation_rate']:.1f}%) - {player['total_points']:.0f} pts")
    
    print()
    
    # 3. SPENDING EFFICIENCY IN TOP PERFORMANCES
    print("3. SPENDING EFFICIENCY IN TOP PERFORMANCES (Lower = Better Value)")
    print("-" * 120)
    players_by_efficiency = sorted(players, 
                                  key=lambda x: (x['spending_efficiency']['avg_spending_above_median'],
                                               -x['total_points']))
    
    for rank, player in enumerate(players_by_efficiency[:10], 1):
        eff = player['spending_efficiency']
        print(f"  {rank:2}. {player['name']:<35} - "
              f"Avg Top: ${eff['avg_spending_above_median']:.2f}m "
              f"Best: ${eff['best_single_efficiency']:.3f}m/pt")
    
    print()
    
    # 4. BEST SINGLE PERFORMANCE
    print("4. BEST SINGLE PERFORMANCE RANKING")
    print("-" * 120)
    players_by_best = sorted(players, 
                            key=lambda x: (-x['best_performance'], -x['total_points']))
    
    for rank, player in enumerate(players_by_best[:10], 1):
        print(f"  {rank:2}. {player['name']:<35} - Peak: {player['best_performance']:.0f} pts "
              f"(Total: {player['total_points']:.0f} pts)")
    
    print()
    
    # 5. REVERSE CHRONOLOGICAL COMPARISON (for tied pairs)
    print("5. REVERSE CHRONOLOGICAL COUNTBACK EXAMPLES")
    print("-" * 120)
    print("Comparing recent form for select player pairs:")
    print()
    
    # Compare a few interesting pairs
    pairs_to_compare = [
        ('Team Overbudget', 'GSR Racing'),
        ('Wu Racing', 'Cocoa Pops'),
        ('Fastlapp', 'Maranello Scuds')
    ]
    
    for name1, name2 in pairs_to_compare:
        p1 = next((p for p in players if p['name'] == name1), None)
        p2 = next((p for p in players if p['name'] == name2), None)
        
        if p1 and p2:
            result = reverse_chronological_countback(p1, p2)
            
            # Get last 5 rounds for comparison
            recent_scores_1 = p1['round_scores'][-5:]
            recent_scores_2 = p2['round_scores'][-5:]
            
            print(f"  {name1} vs {name2}:")
            print(f"    Last 5 rounds: {', '.join([f'{int(s)}' for s in recent_scores_1])}")
            print(f"    Last 5 rounds: {', '.join([f'{int(s)}' for s in recent_scores_2])}")
            
            if result < 0:
                print(f"    → {name1} has better recent form")
            elif result > 0:
                print(f"    → {name2} has better recent form")
            else:
                print(f"    → Identical recent performance")
            print()
    
    print()
    
    # 6. HEAD-TO-HEAD MATRIX (sample)
    print("6. HEAD-TO-HEAD COMPARISON (Top 5 Players)")
    print("-" * 120)
    
    top_5 = players_sorted[:5]
    
    # Print header
    print(f"{'Player':<30}", end="")
    for p in top_5:
        print(f"{p['name'][:12]:>14}", end="")
    print()
    print("-" * 120)
    
    for p1 in top_5:
        print(f"{p1['name']:<30}", end="")
        for p2 in top_5:
            if p1['name'] == p2['name']:
                print(f"{'---':>14}", end="")
            else:
                h2h = calculate_head_to_head(p1, p2)
                print(f"{h2h['wins']:>2}W-{h2h['losses']:>2}L-{h2h['ties']:>2}T", end="  ")
        print()
    
    print()
    print("=" * 120)
    
    # Create comprehensive comparison table
    print("COMPREHENSIVE TIEBREAKER COMPARISON TABLE")
    print("=" * 120)
    print()
    print("If players were ranked ONLY by each alternative criterion:")
    print()
    
    rankings = {
        'Points (Current)': {p['name']: i+1 for i, p in enumerate(players_sorted)},
        'Consistency': {p['name']: i+1 for i, p in enumerate(players_by_consistency)},
        'Participation': {p['name']: i+1 for i, p in enumerate(players_by_participation)},
        'Efficiency': {p['name']: i+1 for i, p in enumerate(players_by_efficiency)},
        'Best Single': {p['name']: i+1 for i, p in enumerate(players_by_best)}
    }
    
    print(f"{'Player':<35} {'Points':<8} {'Consist':<10} {'Particip':<10} {'Efficien':<10} {'BestPerf':<10}")
    print("-" * 120)
    
    for player in players_sorted[:15]:
        name = player['name']
        print(f"{name:<35} ", end="")
        for criterion in ['Points (Current)', 'Consistency', 'Participation', 'Efficiency', 'Best Single']:
            rank = rankings[criterion][name]
            print(f"#{rank:<9}", end="")
        print()
    
    print()
    print("=" * 120)
    
    # Write detailed report to file
    write_detailed_report(players_sorted, players_by_consistency, players_by_participation,
                         players_by_efficiency, players_by_best)

def write_detailed_report(by_points, by_consistency, by_participation, by_efficiency, by_best):
    """Write comprehensive report to file"""
    
    with open('advanced_tiebreaker_analysis.txt', 'w', encoding='utf-8') as f:
        f.write("=" * 120 + "\n")
        f.write("ADVANCED TIEBREAKER ANALYSIS - DETAILED REPORT\n")
        f.write("=" * 120 + "\n\n")
        
        f.write("This report analyzes alternative tiebreaker methods for the leaderboard ranking system.\n")
        f.write("Each method provides a different perspective on player performance.\n\n")
        
        # 1. Consistency Analysis
        f.write("=" * 120 + "\n")
        f.write("1. CONSISTENCY METRIC (Standard Deviation)\n")
        f.write("=" * 120 + "\n\n")
        f.write("CONCEPT: Measures variability in player scores. Lower SD = more consistent performance.\n")
        f.write("ADVANTAGE: Rewards reliability and sustainable performance over volatile results.\n")
        f.write("DISADVANTAGE: May penalize players who take calculated risks or have fewer participations.\n\n")
        
        f.write("TOP 15 BY CONSISTENCY:\n")
        f.write("-" * 120 + "\n")
        f.write(f"{'Rank':<6} {'Player':<35} {'Std Dev':<10} {'CV%':<10} {'Mean':<10} {'Participations':<15}\n")
        f.write("-" * 120 + "\n")
        
        for rank, player in enumerate(by_consistency[:15], 1):
            c = player['consistency']
            p = player['participation']
            sd_str = f"{c['std_dev']:.2f}" if c['std_dev'] != float('inf') else "N/A"
            cv_str = f"{c['coefficient_variation']:.1f}%" if c['coefficient_variation'] != float('inf') else "N/A"
            
            f.write(f"{rank:<6} {player['name']:<35} {sd_str:<10} {cv_str:<10} "
                   f"{c['mean_score']:<10.1f} {p['participations']}/22\n")
        
        f.write("\n\n")
        
        # 2. Participation Analysis
        f.write("=" * 120 + "\n")
        f.write("2. PARTICIPATION COUNT\n")
        f.write("=" * 120 + "\n\n")
        f.write("CONCEPT: Counts number of events where player achieved non-zero score.\n")
        f.write("ADVANTAGE: Rewards commitment and presence throughout the season.\n")
        f.write("DISADVANTAGE: Doesn't account for performance quality in attended events.\n\n")
        
        f.write("TOP 15 BY PARTICIPATION:\n")
        f.write("-" * 120 + "\n")
        f.write(f"{'Rank':<6} {'Player':<35} {'Events':<10} {'Rate':<10} {'Total Points':<15}\n")
        f.write("-" * 120 + "\n")
        
        for rank, player in enumerate(by_participation[:15], 1):
            p = player['participation']
            f.write(f"{rank:<6} {player['name']:<35} {p['participations']}/22     "
                   f"{p['participation_rate']:.1f}%      {player['total_points']:.0f}\n")
        
        f.write("\n\n")
        
        # 3. Spending Efficiency Analysis
        f.write("=" * 120 + "\n")
        f.write("3. SPENDING EFFICIENCY IN TOP PERFORMANCES\n")
        f.write("=" * 120 + "\n\n")
        f.write("CONCEPT: Average spending in rounds where player scored above their median.\n")
        f.write("ADVANTAGE: Identifies players who achieve peak results cost-effectively.\n")
        f.write("DISADVANTAGE: Complex calculation; may not reflect overall budget management.\n\n")
        
        f.write("TOP 15 BY EFFICIENCY:\n")
        f.write("-" * 120 + "\n")
        f.write(f"{'Rank':<6} {'Player':<35} {'Avg Top Spend':<15} {'Best $/pt':<15} {'Total Pts':<12}\n")
        f.write("-" * 120 + "\n")
        
        for rank, player in enumerate(by_efficiency[:15], 1):
            e = player['spending_efficiency']
            best_str = f"${e['best_single_efficiency']:.3f}" if e['best_single_efficiency'] != float('inf') else "N/A"
            
            f.write(f"{rank:<6} {player['name']:<35} ${e['avg_spending_above_median']:<14.2f} "
                   f"{best_str:<15} {player['total_points']:<12.0f}\n")
        
        f.write("\n\n")
        
        # 4. Best Single Performance Analysis
        f.write("=" * 120 + "\n")
        f.write("4. BEST SINGLE PERFORMANCE\n")
        f.write("=" * 120 + "\n\n")
        f.write("CONCEPT: Highest score achieved in any single event.\n")
        f.write("ADVANTAGE: Shows peak capability and potential.\n")
        f.write("DISADVANTAGE: Single event may not reflect overall season performance.\n\n")
        
        f.write("TOP 15 BY BEST PERFORMANCE:\n")
        f.write("-" * 120 + "\n")
        f.write(f"{'Rank':<6} {'Player':<35} {'Peak Score':<15} {'Total Points':<15}\n")
        f.write("-" * 120 + "\n")
        
        for rank, player in enumerate(by_best[:15], 1):
            f.write(f"{rank:<6} {player['name']:<35} {player['best_performance']:<15.0f} "
                   f"{player['total_points']:<15.0f}\n")
        
        f.write("\n\n")
        
        # 5. Recommendations
        f.write("=" * 120 + "\n")
        f.write("RECOMMENDATIONS FOR TIEBREAKER SELECTION\n")
        f.write("=" * 120 + "\n\n")
        
        f.write("RECOMMENDED HIERARCHY FOR TIEBREAKING:\n\n")
        
        f.write("1. TOTAL POINTS (Primary) - Already implemented ✓\n")
        f.write("   Reason: Most direct measure of success\n\n")
        
        f.write("2. TOTAL SPENDING (First Tiebreaker) - Already implemented ✓\n")
        f.write("   Reason: Rewards cost efficiency, industry standard\n\n")
        
        f.write("3. COUNTBACK SYSTEM (Second Tiebreaker) - Already implemented ✓\n")
        f.write("   Reason: Rewards higher peaks and frequency of strong performances\n\n")
        
        f.write("4. REVERSE CHRONOLOGICAL COUNTBACK (Third Tiebreaker) - RECOMMENDED TO ADD\n")
        f.write("   Reason: Objective, simple, rewards current form, motorsport standard\n")
        f.write("   Implementation: Compare R22, then R21, R20, etc. until tie breaks\n\n")
        
        f.write("5. CONSISTENCY (Fourth Tiebreaker) - Alternative option\n")
        f.write("   Reason: Rewards reliability if recent form is identical\n")
        f.write("   Metric: Lower standard deviation ranks higher\n\n")
        
        f.write("6. PARTICIPATION COUNT (Fifth Tiebreaker) - Alternative option\n")
        f.write("   Reason: Rewards commitment if consistency is equal\n")
        f.write("   Metric: More events participated ranks higher\n\n")
        
        f.write("7. ALPHABETICAL (Final Tiebreaker) - Already implemented ✓\n")
        f.write("   Reason: Last resort for truly identical performance\n\n")
        
        f.write("\nNOTE: The current dataset has no ties, so tiebreakers weren't needed.\n")
        f.write("However, the system is prepared for future scenarios with multiple tied players.\n\n")
        
        f.write("=" * 120 + "\n")
        f.write("END OF ADVANCED ANALYSIS\n")
        f.write("=" * 120 + "\n")
    
    print(f"\n✓ Detailed report written to: advanced_tiebreaker_analysis.txt\n")

if __name__ == "__main__":
    analyze_all_tiebreakers()

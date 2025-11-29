import csv
from collections import Counter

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
            'total_spending': total_spending
        })
    
    return players

def get_score_distribution(scores):
    """Get score distribution details"""
    non_zero = [s for s in scores if s > 0]
    counter = Counter(non_zero)
    sorted_scores = sorted(counter.items(), key=lambda x: x[0], reverse=True)
    return sorted_scores, non_zero

def verify_tiebreakers():
    """Verify specific tiebreaker scenarios"""
    
    players = read_leaderboard('leaderboard.csv')
    
    # Sort by total points
    players_sorted = sorted(players, key=lambda x: x['total_points'], reverse=True)
    
    print("=" * 100)
    print("DETAILED TIEBREAKER VERIFICATION")
    print("=" * 100)
    print()
    
    # Group players by same points
    points_groups = {}
    for p in players_sorted:
        pts = p['total_points']
        if pts not in points_groups:
            points_groups[pts] = []
        points_groups[pts].append(p)
    
    # Find groups with multiple players (potential ties)
    tie_groups = {k: v for k, v in points_groups.items() if len(v) > 1}
    
    if not tie_groups:
        print("No players with identical total points - no tiebreakers needed!")
        print()
    else:
        print(f"Found {len(tie_groups)} groups with identical total points:")
        print()
        
        for points, group in sorted(tie_groups.items(), reverse=True):
            print("-" * 100)
            print(f"TIED AT {points:.0f} POINTS - {len(group)} players:")
            print("-" * 100)
            
            for player in group:
                print(f"  • {player['name']:40s} - Spending: ${player['total_spending']:.2f}m")
                
            print()
            print("  TIEBREAKER #1: Total Spending (ascending - lower ranks higher)")
            
            # Sort by spending
            group_by_spending = sorted(group, key=lambda x: x['total_spending'])
            for rank, player in enumerate(group_by_spending, 1):
                print(f"    {rank}. {player['name']:40s} - ${player['total_spending']:.2f}m")
            
            # Check if spending resolves the tie
            spending_values = [p['total_spending'] for p in group]
            if len(set(spending_values)) == len(spending_values):
                print("  ✓ Tie resolved by spending!")
            else:
                print("  ⚠ Spending did not fully resolve tie - countback needed!")
                
                # Show countback details
                print()
                print("  TIEBREAKER #2: Countback System")
                for player in group_by_spending:
                    dist, non_zero = get_score_distribution(player['round_scores'])
                    print(f"    {player['name']}:")
                    print(f"      Events participated: {len(non_zero)}")
                    print(f"      Score distribution (score×count): ", end="")
                    print(", ".join([f"{int(score)}×{count}" for score, count in dist[:10]]))
                
            print()
    
    # Now show the actual final ranking
    print("=" * 100)
    print("VERIFICATION: Checking specific adjacent rankings that might have tiebreakers")
    print("=" * 100)
    print()
    
    # Look at Maranello Scuds (913) vs Still Part Of The Tifosi (911)
    maranello = next((p for p in players if 'Maranello' in p['name']), None)
    tifosi = next((p for p in players if 'Still Part' in p['name']), None)
    
    if maranello and tifosi and abs(maranello['total_points'] - tifosi['total_points']) < 5:
        print("CASE STUDY: Maranello Scuds vs Still Part Of The Tifosi")
        print("-" * 100)
        print(f"Maranello Scuds:         {maranello['total_points']:.0f} pts, ${maranello['total_spending']:.2f}m")
        print(f"Still Part Of The Tifosi: {tifosi['total_points']:.0f} pts, ${tifosi['total_spending']:.2f}m")
        print()
        
        if maranello['total_points'] != tifosi['total_points']:
            print("Different points - primary sort applies. Maranello Scuds ranks higher.")
        else:
            print("Same points - applying tiebreakers...")
            if maranello['total_spending'] < tifosi['total_spending']:
                print(f"Maranello spent less (${maranello['total_spending']:.2f}m < ${tifosi['total_spending']:.2f}m)")
                print("Maranello Scuds ranks higher by spending tiebreaker.")
            elif maranello['total_spending'] > tifosi['total_spending']:
                print(f"Tifosi spent less (${tifosi['total_spending']:.2f}m < ${maranello['total_spending']:.2f}m)")
                print("Still Part Of The Tifosi ranks higher by spending tiebreaker.")
            else:
                print("Same spending - countback would apply...")
        print()
    
    # Look at Green Eggs and Hamilton (864) vs El Gato Gordo (861)
    green_eggs = next((p for p in players if 'Green Eggs' in p['name']), None)
    el_gato = next((p for p in players if 'El Gato' in p['name']), None)
    
    if green_eggs and el_gato:
        print("CASE STUDY: Green Eggs and Hamilton vs El Gato Gordo")
        print("-" * 100)
        print(f"Green Eggs and Hamilton: {green_eggs['total_points']:.0f} pts, ${green_eggs['total_spending']:.2f}m")
        print(f"El Gato Gordo:          {el_gato['total_points']:.0f} pts, ${el_gato['total_spending']:.2f}m")
        print()
        
        if green_eggs['total_points'] != el_gato['total_points']:
            print("Different points - primary sort applies. Green Eggs ranks higher.")
        print()
    
    # Look for any players with same points AND same spending
    print("=" * 100)
    print("CHECKING FOR COMPLEX TIES (same points AND same spending)")
    print("=" * 100)
    print()
    
    for points, group in sorted(tie_groups.items(), reverse=True):
        # Group by spending within this points group
        spending_subgroups = {}
        for player in group:
            spend = player['total_spending']
            if spend not in spending_subgroups:
                spending_subgroups[spend] = []
            spending_subgroups[spend].append(player)
        
        for spending, subgroup in spending_subgroups.items():
            if len(subgroup) > 1:
                print(f"COMPLEX TIE: {len(subgroup)} players with {points:.0f} pts and ${spending:.2f}m spending")
                print("-" * 100)
                for player in subgroup:
                    dist, non_zero = get_score_distribution(player['round_scores'])
                    print(f"{player['name']}:")
                    print(f"  Top 5 scores: {', '.join([f'{int(s)}×{c}' for s, c in dist[:5]])}")
                print()
    
    print("=" * 100)

if __name__ == "__main__":
    verify_tiebreakers()

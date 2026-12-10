import session_analytics
import pandas as pd

def analyze_user_segmentation(user_id):
    analytics = session_analytics.SessionAnalytics()
    session_data = analytics.get_session_data(user_id)
    df = pd.DataFrame(session_data)
    df.groupby('category').size().reset_index(name='count', drop=False)
    print(df)

# Usage
analyze_user_segmentation(123)

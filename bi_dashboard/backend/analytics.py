

    def get_site_clusters(self, wo_data: pd.DataFrame, n_clusters: int = 4) -> Dict[str, Any]:
        """
        Cluster sites based on their outage patterns.
        
        Args:
            wo_data: Work order DataFrame.
            n_clusters: The number of clusters to form.
        
        Returns:
            Dictionary with clustering results.
        """
        logger.info("Starting site clustering analysis.")
        
        if wo_data.empty or 'Site_ID' not in wo_data.columns:
            return {'error': 'No site data available for clustering.'}
        
        # Feature Engineering
        site_features = wo_data.groupby('Site_ID').agg(
            outage_count=('Site_ID', 'size'),
            avg_duration=('Duration_Seconds', 'mean'),
            most_common_rfo=('Final_RFO', lambda x: x.mode()[0] if not x.mode().empty else 'Unknown')
        ).reset_index()
        
        # One-hot encode the most_common_rfo
        rfo_dummies = pd.get_dummies(site_features['most_common_rfo'], prefix='rfo')
        site_features = pd.concat([site_features, rfo_dummies], axis=1)
        site_features = site_features.drop('most_common_rfo', axis=1)
        
        # Prepare data for clustering
        X = site_features.drop('Site_ID', axis=1).fillna(0)
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # K-Means Clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        site_features['cluster'] = kmeans.fit_predict(X_scaled)
        
        # Cluster Summary
        cluster_summary = site_features.groupby('cluster').agg(
            site_count=('Site_ID', 'size'),
            avg_outage_count=('outage_count', 'mean'),
            avg_duration=('avg_duration', 'mean')
        ).reset_index()
        
        logger.info("Site clustering analysis completed.")
        
        return {
            'clusters': site_features.to_dict('records'),
            'summary': cluster_summary.to_dict('records')
        }

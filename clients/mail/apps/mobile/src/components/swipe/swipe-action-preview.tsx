
import { TouchableOpacity, Text, } from 'react-native';

interface SwipeAction {
  label: string;
  color: string;
  onPress: () => void;
}

interface SwipeActionPreviewProps {
  action: SwipeAction;
  width: number;
}

const styles = {
  container: {
    backgroundColor: '#ccc',
    width: 100,
    height: 64,
    justifyContent: 'center' as const,
    alignItems: 'center' as const,
  },
  label: {
    color: 'white',
    fontSize: 13,
    fontWeight: 'bold' as const,
  },
};

const SwipeActionPreview = ({ action, width }: SwipeActionPreviewProps) => {
  const handlePress = () => {
    action.onPress();
  };

  return (
    <TouchableOpacity 
      style={styles.container}
      onPress={handlePress}
    >
      <Text 
        style={styles.label}
      >
        {action.label}
      </Text>
    </TouchableOpacity>
  );
};

export default SwipeActionPreview;

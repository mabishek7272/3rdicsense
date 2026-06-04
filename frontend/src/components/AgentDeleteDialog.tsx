import React, { useState } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Typography,
  TextField,
  Alert,
  Box,
  Stepper,
  Step,
  StepLabel,
  StepContent,
} from '@mui/material';
import { Warning, Delete } from '@mui/icons-material';

interface AgentDeleteDialogProps {
  open: boolean;
  onClose: () => void;
  onConfirm: (agentId: string) => void;
  agent: {
    id: string;
    name?: string;
    cameraCount?: number;
  } | null;
}

const AgentDeleteDialog: React.FC<AgentDeleteDialogProps> = ({
  open,
  onClose,
  onConfirm,
  agent,
}) => {
  const [activeStep, setActiveStep] = useState(0);
  const [confirmationText, setConfirmationText] = useState('');
  const [isDeleting, setIsDeleting] = useState(false);

  const handleClose = () => {
    setActiveStep(0);
    setConfirmationText('');
    setIsDeleting(false);
    onClose();
  };

  const handleNext = () => {
    setActiveStep((prevStep) => prevStep + 1);
  };

  const handleBack = () => {
    setActiveStep((prevStep) => prevStep - 1);
  };

  const handleDelete = async () => {
    if (!agent || confirmationText !== agent.id) {
      return;
    }

    setIsDeleting(true);
    try {
      await onConfirm(agent.id);
      handleClose();
    } catch (error) {
      console.error('Failed to delete agent:', error);
    } finally {
      setIsDeleting(false);
    }
  };

  const steps = [
    {
      label: 'Warning: Permanent Deletion',
      content: (
        <Box>
          <Alert severity="warning" sx={{ mb: 2 }}>
            <Typography variant="h6" gutterBottom>
              ⚠️ This action cannot be undone!
            </Typography>
            <Typography variant="body2">
              You are about to permanently delete this agent and all its associated data.
            </Typography>
          </Alert>

          <Typography variant="body1" gutterBottom>
            <strong>What will be deleted:</strong>
          </Typography>
          <ul>
            <li>Agent configuration and settings</li>
            <li>All camera configurations ({agent?.cameraCount || 0} cameras)</li>
            <li>Historical data and logs</li>
            <li>Connection settings and credentials</li>
          </ul>

          <Typography variant="body1" color="error" sx={{ mt: 2 }}>
            <strong>Agent ID:</strong> {agent?.id}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            <strong>Agent Name:</strong> {agent?.name || 'Unnamed Agent'}
          </Typography>
        </Box>
      ),
    },
    {
      label: 'Final Confirmation',
      content: (
        <Box>
          <Alert severity="error" sx={{ mb: 2 }}>
            <Typography variant="h6" gutterBottom>
              🚨 FINAL WARNING
            </Typography>
            <Typography variant="body2">
              This is your last chance to cancel. Once deleted, this agent and all its data will be permanently lost.
            </Typography>
          </Alert>

          <Typography variant="body1" gutterBottom sx={{ mt: 2 }}>
            To confirm deletion, please type the agent ID exactly as shown below:
          </Typography>
          
          <Box sx={{ 
            p: 2, 
            bgcolor: 'grey.100', 
            borderRadius: 1, 
            fontFamily: 'monospace',
            fontSize: '1.1rem',
            fontWeight: 'bold',
            textAlign: 'center',
            mb: 2,
            border: '2px solid #f44336'
          }}>
            {agent?.id}
          </Box>

          <TextField
            fullWidth
            label="Type agent ID to confirm deletion"
            value={confirmationText}
            onChange={(e) => setConfirmationText(e.target.value)}
            error={confirmationText.length > 0 && confirmationText !== agent?.id}
            helperText={
              confirmationText.length > 0 && confirmationText !== agent?.id
                ? "Agent ID doesn't match. Please type it exactly as shown above."
                : "This confirms you understand the consequences of deletion."
            }
            sx={{ mb: 2 }}
            autoComplete="off"
            spellCheck={false}
          />

          {confirmationText === agent?.id && (
            <Alert severity="success" sx={{ mb: 2 }}>
              ✅ Confirmation text matches. You may now proceed with deletion.
            </Alert>
          )}
        </Box>
      ),
    },
  ];

  return (
    <Dialog 
      open={open} 
      onClose={handleClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: { minHeight: '500px' }
      }}
    >
      <DialogTitle sx={{ 
        display: 'flex', 
        alignItems: 'center', 
        gap: 1,
        bgcolor: 'error.main',
        color: 'error.contrastText'
      }}>
        <Delete />
        Delete Agent: {agent?.name || agent?.id}
      </DialogTitle>

      <DialogContent sx={{ pt: 2 }}>
        <Stepper activeStep={activeStep} orientation="vertical">
          {steps.map((step, index) => (
            <Step key={step.label}>
              <StepLabel
                optional={
                  index === 1 ? (
                    <Typography variant="caption" color="error">
                      Final step - Type agent ID to confirm
                    </Typography>
                  ) : null
                }
              >
                {step.label}
              </StepLabel>
              <StepContent>
                {step.content}
                <Box sx={{ mb: 2, mt: 2 }}>
                  <div>
                    {index === steps.length - 1 ? (
                      <Button
                        variant="contained"
                        color="error"
                        onClick={handleDelete}
                        disabled={confirmationText !== agent?.id || isDeleting}
                        startIcon={<Delete />}
                        sx={{ mr: 1 }}
                      >
                        {isDeleting ? 'Deleting...' : 'DELETE AGENT PERMANENTLY'}
                      </Button>
                    ) : (
                      <Button
                        variant="contained"
                        onClick={handleNext}
                        sx={{ mr: 1 }}
                      >
                        I Understand, Continue
                      </Button>
                    )}
                    <Button
                      onClick={index === 0 ? handleClose : handleBack}
                      disabled={isDeleting}
                    >
                      {index === 0 ? 'Cancel' : 'Back'}
                    </Button>
                  </div>
                </Box>
              </StepContent>
            </Step>
          ))}
        </Stepper>
      </DialogContent>

      <DialogActions sx={{ p: 2, bgcolor: 'grey.50' }}>
        <Typography variant="caption" color="text.secondary" sx={{ flex: 1 }}>
          💡 Tip: You can disconnect the agent instead of deleting it to preserve your configuration.
        </Typography>
        <Button onClick={handleClose} disabled={isDeleting}>
          Cancel
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default AgentDeleteDialog;